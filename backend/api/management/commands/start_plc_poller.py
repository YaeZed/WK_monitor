import time
from django.core.management.base import BaseCommand
import snap7
from snap7.util import get_real, get_bool, set_bool
from snap7.type import Areas
import redis

from api.models import DustReadingRaw

# ---- PLC配置 ----
PLC_CONFIGS = [
    {"ip": "10.1.206.142", "name": "北一运输石门450m"},
    {"ip": "10.1.208.60", "name": "北1105运输顺槽610m"},
    {"ip": "10.1.208.61", "name": "北1105运输顺槽口"},
    {"ip": "10.1.208.62", "name": "北一运输石门一号联巷"},
]
POLLING_INTERVAL = 5

# ---- S7地址定义 ----
# 读取地址
DUST_ADDR = {"area": Areas.MK, "byte": 140, "size": 4}  # 粉尘浓度 MD140
VALVE_STATUS_ADDR = {"area": Areas.PA, "byte": 0, "bit": 0}  # 球阀状态 Q0.0
AUTO_STATUS_ADDR = {"area": Areas.MK, "byte": 10, "bit": 0}  # 自动状态 M10.0
REMOTE_SWITCH_ADDR = {"area": Areas.DB, "db_number": 15, "byte": 1, "bit": 5}  # 远程切换状态 DB15,X1.5

# 写入地址
REMOTE_START_ADDR = {"area": Areas.MK, "byte": 14, "bit": 5}  # 远程启动 M14.5

# Redis连接
redis_client = redis.StrictRedis(host='localhost', port=6379, db=0, decode_responses=True)


class Command(BaseCommand):
    help = '启动后台服务，根据最新的控制逻辑与PLC通信'

    def write_bit(self, client, addr_info, value):
        db_num = addr_info.get('db_number', 0)
        data = client.read_area(addr_info['area'], db_num, addr_info['byte'], 1)
        set_bool(data, 0, addr_info['bit'], value)
        client.write_area(addr_info['area'], db_num, addr_info['byte'], data)

    def read_bit(self, client, addr_info):
        db_num = addr_info.get('db_number', 0)
        data = client.read_area(addr_info['area'], db_num, addr_info['byte'], 1)
        return get_bool(data, 0, addr_info['bit'])

    def handle_control_command(self, client, plc_ip):
        """【核心重构】处理来自Redis的四种精细化控制指令"""
        command_key = f"plc:{plc_ip}:remote_control_command"
        command_value = redis_client.get(command_key)

        if command_value is None:
            return

        command = command_value.upper()

        try:
            if command == 'ENABLE_REMOTE':
                self.stdout.write(self.style.SUCCESS(f"  收到 ENABLE_REMOTE 命令..."))
                self.write_bit(client, REMOTE_SWITCH_ADDR, True)
                self.stdout.write(self.style.SUCCESS(f"    - 远程切换 (DB15.X1.5) 已置为 1，进入远程模式。"))

            elif command == 'DISABLE_REMOTE':
                self.stdout.write(self.style.SUCCESS(f"  收到 DISABLE_REMOTE 命令..."))
                # 安全起见，退出远程模式时，先确保停止阀门
                self.write_bit(client, REMOTE_START_ADDR, False)
                self.write_bit(client, REMOTE_SWITCH_ADDR, False)
                self.stdout.write(self.style.SUCCESS(f"    - 远程切换 (DB15.X1.5) 已置为 0，退出远程模式。"))

            elif command == 'START_VALVE':
                self.stdout.write(self.style.SUCCESS(f"  收到 START_VALVE 命令..."))
                # 在启动阀门前，先检查是否处于远程模式
                is_remote = self.read_bit(client, REMOTE_SWITCH_ADDR)
                if is_remote:
                    self.write_bit(client, REMOTE_START_ADDR, True)
                    self.stdout.write(self.style.SUCCESS(f"    - (远程模式下) 远程启动 (M14.5) 已置为 1。"))
                else:
                    self.stdout.write(self.style.WARNING(f"    - 操作忽略：PLC当前为自动模式，无法启动阀门。"))

            elif command == 'STOP_VALVE':
                self.stdout.write(self.style.SUCCESS(f"  收到 STOP_VALVE 命令..."))
                self.write_bit(client, REMOTE_START_ADDR, False)
                self.stdout.write(self.style.SUCCESS(f"    - 远程启动 (M14.5) 已置为 0。"))

            else:
                self.stdout.write(self.style.WARNING(f"  收到未知命令: '{command_value}'"))

            redis_client.delete(command_key)

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  执行远程控制命令 '{command}' 失败: {e}"))

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('多PLC统一通信及数据记录服务已启动...'))

        while True:
            for plc_info in PLC_CONFIGS:
                plc_ip = plc_info['ip']
                plc_name = plc_info['name']
                self.stdout.write(f"--- 正在处理PLC: {plc_name} ({plc_ip}) ---")

                client = snap7.client.Client()
                try:
                    client.connect(plc_ip, 0, 1)

                    # 1. 检查并执行控制命令
                    self.handle_control_command(client, plc_ip)

                    # 2. 读取所有需要的状态数据并存入Redis
                    # 读取粉尘浓度
                    data_dust = client.read_area(DUST_ADDR['area'], 0, DUST_ADDR['byte'], DUST_ADDR['size'])
                    dust_value = get_real(data_dust, 0)
                    redis_client.set(f"plc:{plc_ip}:dust_concentration", f"{dust_value:.2f}")
                    self.stdout.write(f"  粉尘浓度: {dust_value:.2f} mg/m³")

                    # 写入数据库
                    # try:
                    #     DustReadingRaw.objects.create(
                    #         plc_ip=plc_ip,
                    #         plc_name=plc_name,
                    #         concentration=dust_value
                    #     )
                    #     self.stdout.write(self.style.SUCCESS("   -> 已成功存入历史数据库"))
                    # except Exception as db_error:
                    #     self.stdout.write(self.style.ERROR(f"  -> 存入数据库失败: {db_error}"))

                    # 读取球阀状态
                    valve_status = self.read_bit(client, VALVE_STATUS_ADDR)
                    redis_client.set(f"plc:{plc_ip}:valve_status", str(valve_status))
                    self.stdout.write(f"  球阀状态: {'开启' if valve_status else '关闭'}")

                    # 读取自动状态
                    auto_status = self.read_bit(client, AUTO_STATUS_ADDR)
                    redis_client.set(f"plc:{plc_ip}:auto_status", str(auto_status))
                    self.stdout.write(f"  自动状态: {'自动' if auto_status else '手动'}")

                    # 【核心】读取远程切换状态，并存入Redis供API判断
                    remote_switch_status = self.read_bit(client, REMOTE_SWITCH_ADDR)
                    redis_client.set(f"plc:{plc_ip}:remote_switch_status", str(remote_switch_status))
                    self.stdout.write(f"  远程/自动模式切换(DB15.X1.5): {'远程' if remote_switch_status else '自动'}")

                except Exception as e:
                    self.stdout.write(self.style.ERROR(f"  处理PLC {plc_ip} 时发生错误: {e}"))
                finally:
                    if client.get_connected():
                        client.disconnect()

            self.stdout.write("=== 所有PLC处理完毕，等待下一次循环... ===")
            time.sleep(POLLING_INTERVAL)
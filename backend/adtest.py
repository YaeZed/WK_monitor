import snap7
from snap7.util import set_bool
from snap7.type import Areas
import argparse
import sys

# 我们将同时测试 M区 和 Q区 的地址
REMOTE_CONTROL_ADDR = {"area": Areas.MK, "byte": 14, "bit": 3, "name": "远程控制(M14.3)"}
BALL_VALVE_ADDR = {"area": Areas.PA, "byte": 0, "bit": 0, "name": "球阀(Q0.0)"}


def execute_test(plc_ip: str, turn_on: bool, target_addr: dict, method: int):
    """
    根据选择的方法执行写入测试
    """
    client = snap7.client.Client()
    action_text = "开启" if turn_on else "关闭"

    # 根据方法三，决定连接的插槽号
    slot_to_use = 0 if method == 3 else 1

    try:
        print(f"\n===== [方法 {method}] - 目标: {target_addr['name']} - 操作: {action_text} =====")
        print(f"正在使用 Rack=0, Slot={slot_to_use} 连接到 PLC {plc_ip}...")
        client.connect(plc_ip, 0, slot_to_use)
        print("连接成功！")

        if method == 1 or method == 3:  # 标准的“读-改-写”方法
            print("执行方式: 读取整个字节 -> 修改位 -> 写回整个字节")
            data = client.read_area(target_addr['area'], 0, target_addr['byte'], 1)
            print(f"读取到原始字节值: {data.hex()}")
            set_bool(data, 0, target_addr['bit'], turn_on)
            print(f"准备写入的目标字节值: {data.hex()}")
            client.write_area(target_addr['area'], 0, target_addr['byte'], data)

        elif method == 2:  # 直接位写入方法
            print("执行方式: 直接写入单个位 (write_bit)")
            # write_bit 需要一个包含布尔值的 bytearray
            data_to_write = bytearray([turn_on])
            client.write_bit(target_addr['area'], 0, target_addr['byte'], target_addr['bit'], data_to_write)

        print(f"✅ [方法 {method}] 指令发送成功!")

    except Exception as e:
        print(f"❌ [方法 {method}] 操作失败: {e}")
    finally:
        if client.get_connected():
            client.disconnect()
        print("连接已断开。")
        print("=" * 60)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="高级写入测试脚本，用于排查S7通信细节")
    parser.add_argument("ip_address", type=str, help="目标PLC的IP地址")
    parser.add_argument("target", type=str, choices=['REMOTE', 'VALVE'], help="要控制的目标 (REMOTE 或 VALVE)")
    parser.add_argument("state", type=str, choices=['ON', 'OFF'], help="要执行的操作 (ON 或 OFF)")
    args = parser.parse_args()

    command_to_send = True if args.state.upper() == 'ON' else False
    target = REMOTE_CONTROL_ADDR if args.target.upper() == 'REMOTE' else BALL_VALVE_ADDR

    # 依次执行三种测试方法
    for test_method in [1, 2, 3]:
        execute_test(args.ip_address, command_to_send, target, test_method)
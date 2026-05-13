import snap7
from snap7.util import set_bool
from snap7.type import Areas
import argparse
import sys

# ---- S7地址定义 ----
# 远程控制地址 M14.3 (在snap7中是MK区域)
TARGET_ADDR = {"area": Areas.MK, "byte": 14, "bit": 3}


def send_plc_command(plc_ip: str, turn_on: bool):
    """
    连接到指定的PLC，并向远程控制地址写入命令。

    :param plc_ip: 目标PLC的IP地址
    :param turn_on: True表示开启，False表示关闭
    """
    client = snap7.client.Client()
    action_text = "开启" if turn_on else "关闭"

    try:
        print(f"--- 准备向PLC {plc_ip} 发送指令 ---")
        print(f"目标操作: {action_text}远程控制 (地址: M14.3)")

        print("正在连接PLC...")
        client.connect(plc_ip, 0, 1)
        print("连接成功！")

        # 使用安全的“读-改-写”操作
        print("正在读取当前字节数据...")
        data = client.read_area(TARGET_ADDR['area'], 0, TARGET_ADDR['byte'], 1)
        print(f"读取到字节 M14 的原始值: {data.hex()}")

        # 修改第3位 (bit 3) 的值
        set_bool(data, 0, TARGET_ADDR['bit'], turn_on)
        print(f"修改后字节 M14 的目标值: {data.hex()}")

        # 将修改后的字节写回PLC
        print("正在写入新数据到PLC...")
        client.write_area(TARGET_ADDR['area'], 0, TARGET_ADDR['byte'], data)

        print("\n-----------------------------------------")
        print(f"✅ 指令发送成功: {action_text}远程控制")
        print("-----------------------------------------")

    except Exception as e:
        print("\n!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print(f"❌ 操作失败: {e}")
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        sys.exit(1)  # 发生错误时退出
    finally:
        if client.get_connected():
            client.disconnect()
            print("连接已断开。")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="独立的西门子S7 PLC远程控制写入测试脚本")
    parser.add_argument("ip_address", type=str, help="目标PLC的IP地址 (例如: 10.1.208.62)")
    parser.add_argument("state", type=str, help="要执行的操作 (例如: ON, OFF, true, 1)")

    args = parser.parse_args()

    input_state = args.state.upper()
    positive_choices = ['ON', 'TRUE', '1']

    if input_state in positive_choices:
        command_to_send = True
    else:
        command_to_send = False

    send_plc_command(args.ip_address, command_to_send)
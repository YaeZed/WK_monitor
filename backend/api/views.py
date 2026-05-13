from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, generics
from datetime import timedelta
from django.utils import timezone
import redis

# 导入我们创建的模型和序列化器
from .models import DustReadingRaw, DustReadingMinute, DustReadingHour
from .serializers import BaseReadingSerializer

# ---- PLC配置 ----
PLC_CONFIGS = [
    {"ip": "10.1.206.142", "name": "北一运输石门450m"},
    {"ip": "10.1.208.60", "name": "北1105运输顺槽610m"},
    {"ip": "10.1.208.61", "name": "北1105运输顺槽口"},
    {"ip": "10.1.208.62", "name": "北一运输石门一号联巷"},
]

# Redis连接
redis_client = redis.StrictRedis(host='localhost', port=6379, db=0, decode_responses=True)


class PLCStatusAPIView(APIView):
    """
    提供指定IP地址的PLC的最新状态（实时）。
    【已更新】增加了远程/自动模式的状态反馈。
    """

    def get(self, request, plc_ip, *args, **kwargs):
        # 从Redis获取由poller脚本写入的最新数据
        dust_value = redis_client.get(f"plc:{plc_ip}:dust_concentration")
        valve_status_str = redis_client.get(f"plc:{plc_ip}:valve_status")
        remote_switch_str = redis_client.get(f"plc:{plc_ip}:remote_switch_status")  # 新增：远程切换状态
        auto_status_str = redis_client.get(f"plc:{plc_ip}:auto_status")  # 新增：自动状态

        plc_id = None
        plc_name = "未知设备"
        for index, config in enumerate(PLC_CONFIGS):
            if config["ip"] == plc_ip:
                plc_id = index + 1
                plc_name = config["name"]
                break

        # 根据远程切换状态决定当前模式
        current_mode = "自动模式"
        if remote_switch_str == 'True':
            current_mode = "远程手动"

        valve_status_text = "未知"
        if valve_status_str == 'True':
            valve_status_text = "开启"
        elif valve_status_str == 'False':
            valve_status_text = "关闭"

        data = {
            "plcId": plc_id,
            "plcName": plc_name,
            "plcStatus": "运行中",
            "plcIP": plc_ip,
            "applyScene": "降尘",
            "valveStatus": valve_status_text,
            "dustConcentration": float(dust_value) if dust_value is not None else None,
            "currentMode": current_mode,  # 新增：给前端的当前模式
            "isAuto": auto_status_str == 'True'  # 新增：自动状态bool值
        }
        return Response(data)


class PLCControlAPIView(APIView):
    """
    【已重构】
    接收前端更丰富的指令集，并将其写入Redis供poller执行。
    去除了API层的状态检查，将所有逻辑判断移至poller层。
    """

    def post(self, request, plc_ip, *args, **kwargs):
        action = request.data.get('action', '').upper()

        # 定义合法的指令集
        valid_actions = ['ENABLE_REMOTE', 'DISABLE_REMOTE', 'START_VALVE', 'STOP_VALVE']

        if action not in valid_actions:
            return Response(
                {"error": f"无效的指令，只接受 {valid_actions}。"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 直接将合法的指令写入Redis
        command_key = f"plc:{plc_ip}:remote_control_command"
        redis_client.set(command_key, action, ex=10)

        return Response(
            {"message": f"指令 '{action}' 已成功发送。"},
            status=status.HTTP_200_OK
        )

class HistoricalDustAPIView(generics.ListAPIView):
    """
    智能查询粉尘浓度历史数据。 (此部分无改动)
    """
    serializer_class = BaseReadingSerializer

    def get_queryset(self):
        # ... (代码无改动)
        plc_ip = self.request.query_params.get('plc_ip')
        start_date_str = self.request.query_params.get('start_date')
        end_date_str = self.request.query_params.get('end_date')
        now = timezone.now()

        try:
            start_date = timezone.datetime.fromisoformat(start_date_str) if start_date_str else now - timedelta(
                days=365)
            end_date = timezone.datetime.fromisoformat(end_date_str) if end_date_str else now

            if end_date_str:
                end_date = end_date.replace(hour=23, minute=59, second=59, microsecond=999999)

            if timezone.is_naive(start_date):
                start_date = timezone.make_aware(start_date)
            if timezone.is_naive(end_date):
                end_date = timezone.make_aware(end_date)

        except (ValueError, TypeError):
            return DustReadingRaw.objects.none()

        time_delta = end_date - start_date

        if time_delta <= timedelta(days=7):
            model = DustReadingRaw
            print(f"查询历史数据，使用表: {model.__name__}")
            queryset = model.objects.all().values(
                'plc_ip', 'plc_name', 'timestamp', 'concentration'
            )
        elif time_delta <= timedelta(days=90):
            model = DustReadingMinute
            print(f"查询历史数据，使用表: {model.__name__}")
            queryset = model.objects.all().values(
                'plc_ip', 'plc_name', 'timestamp',
                'avg_concentration', 'max_concentration', 'min_concentration'
            )
        else:
            model = DustReadingHour
            print(f"查询历史数据，使用表: {model.__name__}")
            queryset = model.objects.all().values(
                'plc_ip', 'plc_name', 'timestamp',
                'avg_concentration', 'max_concentration', 'min_concentration'
            )

        if plc_ip:
            queryset = queryset.filter(plc_ip=plc_ip)

        queryset = queryset.filter(timestamp__gte=start_date, timestamp__lte=end_date)

        return queryset
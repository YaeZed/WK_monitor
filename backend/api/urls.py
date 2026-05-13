from django.urls import re_path
from .views import PLCStatusAPIView, PLCControlAPIView, HistoricalDustAPIView

# 使用正则表达式确保能正确匹配IP地址
# (?P<plc_ip>...) 会捕获IP地址并将其作为名为 plc_ip 的参数传递给视图
ip_pattern = r'(?P<plc_ip>(?:[0-9]{1,3}\.){3}[0-9]{1,3})'

urlpatterns = [
    # --- 实时数据接口 ---
    # 示例: GET /api/v1/plc/10.1.208.60/status/
    re_path(f'^plc/{ip_pattern}/status/$', PLCStatusAPIView.as_view(), name='api-plc-status'),

    # --- 控制接口  ---
    # 示例: POST /api/v1/plc/10.1.208.60/control/
    re_path(f'^plc/{ip_pattern}/control/$', PLCControlAPIView.as_view(), name='api-plc-control'),

    # --- 历史数据查询接口 ---
    # 示例: GET /api/v1/history/dust/?plc_ip=10.1.208.60&start_date=2025-10-17
    re_path(r'^history/dust/$', HistoricalDustAPIView.as_view(), name='api-history-dust'),
]
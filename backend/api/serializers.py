from rest_framework import serializers


class BaseReadingSerializer(serializers.Serializer):
    """
    定义一个统一的输出格式，用于所有历史数据查询。
    """
    plc_ip = serializers.CharField()
    plc_name = serializers.CharField()
    timestamp = serializers.DateTimeField()

    # 根据聚合级别的不同，这些字段可能不存在，所以设置为非必需
    concentration = serializers.FloatField(required=False, allow_null=True)
    avg_concentration = serializers.FloatField(required=False, allow_null=True)
    max_concentration = serializers.FloatField(required=False, allow_null=True)
    min_concentration = serializers.FloatField(required=False, allow_null=True)
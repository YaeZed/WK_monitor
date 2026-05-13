from django.db import models
from django.db.models import Avg, Max, Min
from django.utils import timezone

class DustReadingRaw(models.Model):
    """存储原始的高频采集数据"""
    plc_ip = models.CharField(max_length=15, db_index=True)
    plc_name = models.CharField(max_length=100)
    concentration = models.FloatField(help_text="粉尘浓度 (mg/m³)")
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "原始粉尘读数"
        verbose_name_plural = verbose_name

class DustReadingMinute(models.Model):
    """存储分钟级的聚合数据"""
    plc_ip = models.CharField(max_length=15, db_index=True)
    plc_name = models.CharField(max_length=100)
    avg_concentration = models.FloatField(help_text="分钟平均浓度")
    max_concentration = models.FloatField(help_text="分钟最大浓度")
    min_concentration = models.FloatField(help_text="分钟最小浓度")
    timestamp = models.DateTimeField(db_index=True, help_text="该分钟的起始时间")

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "分钟聚合读数"
        verbose_name_plural = verbose_name

class DustReadingHour(models.Model):
    """存储小时级的聚合数据"""
    plc_ip = models.CharField(max_length=15, db_index=True)
    plc_name = models.CharField(max_length=100)
    avg_concentration = models.FloatField(help_text="小时平均浓度")
    max_concentration = models.FloatField(help_text="小时最大浓度")
    min_concentration = models.FloatField(help_text="小时最小浓度")
    timestamp = models.DateTimeField(db_index=True, help_text="该小时的起始时间")

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "小时聚合读数"
        verbose_name_plural = verbose_name
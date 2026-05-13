from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models.functions import TruncMinute, TruncHour
from django.db.models import Avg, Max, Min
from api.models import DustReadingRaw, DustReadingMinute, DustReadingHour
from datetime import timedelta


class Command(BaseCommand):
    help = '聚合粉尘浓度数据，并清理旧的原始数据。建议每天定时执行一次。'

    def handle(self, *args, **kwargs):
        now = timezone.now()
        self.stdout.write(f"[{now.strftime('%Y-%m-%d %H:%M:%S')}] 开始执行数据聚合任务...")

        # --- 1. 聚合“原始数据(秒级)”到“分钟数据” ---
        # 为确保数据完整性，我们聚合处理2天前的原始数据
        # (保留最近48小时的原始高频数据)
        raw_cleanup_cutoff = now - timedelta(days=2)
        raw_to_aggregate = DustReadingRaw.objects.filter(timestamp__lt=raw_cleanup_cutoff)

        if raw_to_aggregate.exists():
            # 按PLC IP和分钟进行分组聚合
            minute_aggregated_data = raw_to_aggregate.annotate(
                minute=TruncMinute('timestamp')
            ).values('plc_ip', 'plc_name', 'minute').annotate(
                avg_concentration=Avg('concentration'),
                max_concentration=Max('concentration'),
                min_concentration=Min('concentration')
            )

            created_minute_count = 0
            for data in minute_aggregated_data:
                # 使用 update_or_create 避免重复创建
                _, created = DustReadingMinute.objects.update_or_create(
                    plc_ip=data['plc_ip'],
                    timestamp=data['minute'],
                    defaults={
                        'plc_name': data['plc_name'],
                        'avg_concentration': data['avg_concentration'],
                        'max_concentration': data['max_concentration'],
                        'min_concentration': data['min_concentration'],
                    }
                )
                if created:
                    created_minute_count += 1

            if created_minute_count > 0:
                self.stdout.write(self.style.SUCCESS(f"  成功聚合了 {created_minute_count} 条分钟级数据。"))

            # 删除已聚合的原始数据
            deleted_raw_count, _ = raw_to_aggregate.delete()
            self.stdout.write(self.style.SUCCESS(f"  成功删除了 {deleted_raw_count} 条旧的原始数据。"))
        else:
            self.stdout.write("  没有需要聚合的旧原始数据。")

        # --- 2. 聚合“分钟数据”到“小时数据” ---
        # 我们聚合处理8天前的分钟级数据
        # (保留最近7天的分钟级数据)
        minute_cleanup_cutoff = now - timedelta(days=8)
        minute_to_aggregate = DustReadingMinute.objects.filter(timestamp__lt=minute_cleanup_cutoff)

        if minute_to_aggregate.exists():
            hour_aggregated_data = minute_to_aggregate.annotate(
                hour=TruncHour('timestamp')
            ).values('plc_ip', 'plc_name', 'hour').annotate(
                avg_concentration=Avg('avg_concentration'),
                max_concentration=Max('max_concentration'),
                min_concentration=Min('min_concentration')
            )

            created_hour_count = 0
            for data in hour_aggregated_data:
                _, created = DustReadingHour.objects.update_or_create(
                    plc_ip=data['plc_ip'],
                    timestamp=data['hour'],
                    defaults={
                        'plc_name': data['plc_name'],
                        'avg_concentration': data['avg_concentration'],
                        'max_concentration': data['max_concentration'],
                        'min_concentration': data['min_concentration'],
                    }
                )
                if created:
                    created_hour_count += 1

            if created_hour_count > 0:
                self.stdout.write(self.style.SUCCESS(f"  成功聚合了 {created_hour_count} 条小时级数据。"))

            deleted_minute_count, _ = minute_to_aggregate.delete()
            self.stdout.write(self.style.SUCCESS(f"  成功删除了 {deleted_minute_count} 条旧的分钟级数据。"))
        else:
            self.stdout.write("  没有需要聚合的旧分钟级数据。")

        self.stdout.write(f"[{timezone.now().strftime('%Y-%m-%d %H:%M:%S')}] 数据聚合任务执行完毕。")
"""
Kafka客户端配置和连接管理
"""

import asyncio
import logging
from typing import Optional, Dict, Any, List
from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
from aiokafka.errors import KafkaError
from app.core.config import settings

logger = logging.getLogger(__name__)


class KafkaClient:
    """Kafka异步客户端"""
    
    def __init__(self):
        self.bootstrap_servers = settings.kafka.bootstrap_servers
        self.producer: Optional[AIOKafkaProducer] = None
        self.consumers: Dict[str, AIOKafkaConsumer] = {}
        self._producer_started = False
        
    async def start_producer(self) -> bool:
        """启动Kafka生产者"""
        try:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda x: x.encode('utf-8') if isinstance(x, str) else x,
                key_serializer=lambda x: x.encode('utf-8') if isinstance(x, str) else x,
                retry_backoff_ms=1000,
                retries=3,
                acks='all',
                enable_idempotence=True,
                compression_type='gzip'
            )
            
            await self.producer.start()
            self._producer_started = True
            logger.info("Kafka producer started successfully")
            return True
            
        except KafkaError as e:
            logger.error(f"Failed to start Kafka producer: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error starting Kafka producer: {e}")
            return False
    
    async def stop_producer(self):
        """停止Kafka生产者"""
        if self.producer and self._producer_started:
            try:
                await self.producer.stop()
                self._producer_started = False
                logger.info("Kafka producer stopped")
            except Exception as e:
                logger.error(f"Error stopping Kafka producer: {e}")
    
    async def create_consumer(
        self, 
        topics: List[str], 
        group_id: str,
        auto_offset_reset: str = 'latest'
    ) -> Optional[AIOKafkaConsumer]:
        """创建Kafka消费者"""
        try:
            consumer = AIOKafkaConsumer(
                *topics,
                bootstrap_servers=self.bootstrap_servers,
                group_id=group_id,
                auto_offset_reset=auto_offset_reset,
                enable_auto_commit=True,
                auto_commit_interval_ms=1000,
                value_deserializer=lambda m: m.decode('utf-8') if m else None,
                key_deserializer=lambda m: m.decode('utf-8') if m else None
            )
            
            await consumer.start()
            self.consumers[group_id] = consumer
            logger.info(f"Kafka consumer created for topics {topics} with group {group_id}")
            return consumer
            
        except KafkaError as e:
            logger.error(f"Failed to create Kafka consumer: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error creating Kafka consumer: {e}")
            return None
    
    async def stop_consumer(self, group_id: str):
        """停止指定的消费者"""
        if group_id in self.consumers:
            try:
                await self.consumers[group_id].stop()
                del self.consumers[group_id]
                logger.info(f"Kafka consumer {group_id} stopped")
            except Exception as e:
                logger.error(f"Error stopping Kafka consumer {group_id}: {e}")
    
    async def stop_all_consumers(self):
        """停止所有消费者"""
        for group_id in list(self.consumers.keys()):
            await self.stop_consumer(group_id)
    
    async def send_message(
        self, 
        topic: str, 
        message: str, 
        key: Optional[str] = None,
        partition: Optional[int] = None
    ) -> bool:
        """发送消息到指定topic"""
        if not self.producer or not self._producer_started:
            logger.error("Producer not started")
            return False
        
        try:
            future = await self.producer.send(
                topic=topic,
                value=message,
                key=key,
                partition=partition
            )
            
            # 等待消息发送确认
            record_metadata = await future
            logger.debug(
                f"Message sent to topic {record_metadata.topic} "
                f"partition {record_metadata.partition} "
                f"offset {record_metadata.offset}"
            )
            return True
            
        except KafkaError as e:
            logger.error(f"Failed to send message to topic {topic}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending message: {e}")
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            # 尝试获取集群元数据
            if self.producer and self._producer_started:
                metadata = await self.producer.client.fetch_metadata()
                broker_count = len(metadata.brokers)
                
                return {
                    "status": "healthy",
                    "broker_count": broker_count,
                    "producer_started": self._producer_started,
                    "consumer_count": len(self.consumers)
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": "Producer not started",
                    "producer_started": False,
                    "consumer_count": len(self.consumers)
                }
                
        except Exception as e:
            logger.error(f"Kafka health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "producer_started": self._producer_started,
                "consumer_count": len(self.consumers)
            }


# 全局Kafka客户端实例
kafka_client = KafkaClient()


async def init_kafka() -> bool:
    """初始化Kafka连接"""
    try:
        success = await kafka_client.start_producer()
        if success:
            logger.info("Kafka initialized successfully")
        else:
            logger.error("Failed to initialize Kafka")
        return success
    except Exception as e:
        logger.error(f"Error initializing Kafka: {e}")
        return False


async def close_kafka():
    """关闭Kafka连接"""
    try:
        await kafka_client.stop_all_consumers()
        await kafka_client.stop_producer()
        logger.info("Kafka connections closed")
    except Exception as e:
        logger.error(f"Error closing Kafka connections: {e}")


async def get_kafka_client() -> KafkaClient:
    """获取Kafka客户端实例"""
    return kafka_client
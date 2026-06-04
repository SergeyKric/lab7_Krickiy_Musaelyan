from __future__ import annotations

import json
from typing import Any

import redis
from flask import current_app
from redis import Redis
from redis.exceptions import RedisError


class CacheService:
    _client: Redis | None = None

    @classmethod
    def _get_client(cls) -> Redis:
        if cls._client is None:
            cls._client = redis.Redis(
                host=current_app.config["REDIS_HOST"],
                port=current_app.config["REDIS_PORT"],
                password=current_app.config["REDIS_PASSWORD"],
                db=current_app.config["REDIS_DB"],
                decode_responses=True,
                socket_connect_timeout=1,
                socket_timeout=1,
            )
        return cls._client

    @staticmethod
    def _warn(operation: str, error: Exception):
        current_app.logger.warning("Redis %s failed: %s", operation, error)

    @classmethod
    def _remove_keys(cls, keys: list[str]) -> int:
        if not keys:
            return 0
        client = cls._get_client()
        try:
            return int(client.unlink(*keys))
        except RedisError:
            return int(client.delete(*keys))

    @classmethod
    def get(cls, key: str) -> Any | None:
        try:
            raw_value = cls._get_client().get(key)
            if raw_value is None:
                current_app.logger.info("Cache miss: %s", key)
                return None
            current_app.logger.info("Cache hit: %s", key)
            return json.loads(raw_value)
        except (RedisError, json.JSONDecodeError) as error:
            cls._warn("get", error)
            return None

    @classmethod
    def set(cls, key: str, value: Any, ttl: int | None = None) -> bool:
        effective_ttl = ttl if ttl is not None else current_app.config["CACHE_TTL_DEFAULT"]
        if int(effective_ttl) <= 0:
            current_app.logger.warning("Redis set skipped because TTL is not positive: %s", key)
            return False
        try:
            cls._get_client().setex(key, int(effective_ttl), json.dumps(value, default=str))
            return True
        except (RedisError, TypeError, ValueError) as error:
            cls._warn("set", error)
            return False

    @classmethod
    def delete(cls, key: str) -> int:
        try:
            deleted = cls._remove_keys([key])
            if deleted:
                current_app.logger.info("Cache invalidated: %s", key)
            return int(deleted)
        except RedisError as error:
            cls._warn("delete", error)
            return 0

    @classmethod
    def delete_many(cls, keys: list[str]) -> int:
        if not keys:
            return 0
        try:
            deleted = cls._remove_keys(keys)
            current_app.logger.info("Cache invalidated: %s", ", ".join(keys))
            return int(deleted)
        except RedisError as error:
            cls._warn("delete_many", error)
            return 0

    @classmethod
    def delete_by_pattern(cls, pattern: str) -> int:
        try:
            client = cls._get_client()
            deleted = 0
            batch: list[str] = []
            for key in client.scan_iter(match=pattern, count=100):
                batch.append(key)
                if len(batch) >= 100:
                    deleted += cls._remove_keys(batch)
                    batch = []
            if batch:
                deleted += cls._remove_keys(batch)
            current_app.logger.info("Cache invalidated: %s", pattern)
            return deleted
        except RedisError as error:
            cls._warn("delete_by_pattern", error)
            return 0

    @classmethod
    def exists(cls, key: str) -> bool | None:
        try:
            return bool(cls._get_client().exists(key))
        except RedisError as error:
            cls._warn("exists", error)
            return None

    @classmethod
    def ping(cls) -> bool:
        try:
            return bool(cls._get_client().ping())
        except RedisError as error:
            cls._warn("ping", error)
            return False

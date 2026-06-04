PREFIX = "wp"


class CacheKeys:
    @staticmethod
    def items_list(user_id: int, page: int, limit: int) -> str:
        return f"{PREFIX}:items:list:user:{user_id}:page:{page}:limit:{limit}"

    @staticmethod
    def items_list_pattern() -> str:
        return f"{PREFIX}:items:list:*"

    @staticmethod
    def item(item_id: int) -> str:
        return f"{PREFIX}:items:item:{item_id}"

    @staticmethod
    def user_profile(user_id: int) -> str:
        return f"{PREFIX}:users:profile:{user_id}"

    @staticmethod
    def file_meta(file_id: str) -> str:
        return f"{PREFIX}:files:{file_id}:meta"

    @staticmethod
    def access_session(user_id: int, jti: str) -> str:
        return f"{PREFIX}:auth:user:{user_id}:access:{jti}"

    @staticmethod
    def access_sessions_pattern(user_id: int) -> str:
        return f"{PREFIX}:auth:user:{user_id}:access:*"

    @staticmethod
    def refresh_session(user_id: int, jti: str) -> str:
        return f"{PREFIX}:auth:user:{user_id}:refresh:{jti}"

    @staticmethod
    def refresh_sessions_pattern(user_id: int) -> str:
        return f"{PREFIX}:auth:user:{user_id}:refresh:*"

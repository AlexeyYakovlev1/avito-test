class AppException(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message

def error_response(code: str, message: str) -> dict:
    return { "error": { "code": code, "message": message } }
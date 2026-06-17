import logging


class Errors:
    __logger: logging.Logger
    __errors: list[int] = []

    def __init__(self, logger: logging.Logger):
        self.__logger = logger

    def add(self, error: int | None, message: str | None):
        if not error:
            return None

        self.__errors.append(error)
        self.__logger.error(message)

    def maybe_exit(self):
        if len(self.__errors) > 0:
            exit(self.__errors[-1])

from .base import LanguageParser


class ParserRegistry:

    def __init__(self):

        self._parsers: dict[
            str,
            LanguageParser
        ] = {}

    def register(
        self,
        parser: LanguageParser,
    ) -> None:

        self._parsers[
            parser.language
        ] = parser

    def get(
        self,
        language: str,
    ) -> LanguageParser | None:

        return self._parsers.get(
            language
        )

    def supported_languages(
        self,
    ) -> list[str]:

        return sorted(
            self._parsers.keys()
        )
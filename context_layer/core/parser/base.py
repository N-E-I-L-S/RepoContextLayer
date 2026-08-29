from abc import ABC, abstractmethod

from ..models.file import RepositoryFile
from ..models.context import RepositoryContext


class LanguageParser(ABC):

    @property
    @abstractmethod
    def language(self) -> str:
        """Language handled by this parser."""
        pass

    @abstractmethod
    def parse(
        self,
        file: RepositoryFile,
        context: RepositoryContext,
    ) -> None:
        """Parse a file and add information to RepositoryContext."""
        pass
from abc import ABC, abstractmethod

from ..models.file import RepositoryFile
from ..models.context import RepositoryContext

class LanguageParser(ABC):

    @property
    @abstractmethod
    def language(self) -> str:
        pass

    @abstractmethod
    def parse(
        self,
        file: RepositoryFile,
        context: RepositoryContext,
    ) -> None:
        pass
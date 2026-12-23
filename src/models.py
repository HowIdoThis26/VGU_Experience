from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse
from datetime import datetime
@dataclass 
class ThreatRecord: 
    id : str 
    url: str 
    url_status : str
    url_link : str
    threat : str
    tags : Optional[list]
    reporter: str
    dateadded : str
    last_online : Optional[str] = None
    def __post_init__(self):
        self._parsed_url = urlparse(self.url)
        if not self.dateadded : 
            self._added_at = self.date = self.time = None
        else:
            try : 
                self._added_at = datetime.strptime(self.dateadded, "%Y-%m-%d %H:%M:%S UTC")
                self.date = self._added_at.date()
                self.time = self._added_at.time() 
            except (ValueError,TypeError): 
                self._added_at = self.date = self.time = None
    @property
    def scheme(self) -> str:
        return self._parsed_url.scheme
    @property
    def hostname(self) -> str:
        return self._parsed_url.hostname or ""
    @property
    def path(self) -> str:
        return self._parsed_url.path
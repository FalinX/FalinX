from . import jobsdb, jobthai, linkedin
from .remote import himalayas, jobicy, remoteok, remotive, weworkremotely

SOURCES = {
    # Thailand
    "jobthai": jobthai,
    "linkedin": linkedin,
    "jobsdb": jobsdb,
    # Worldwide remote (only jobs open to someone in Thailand are kept)
    "remotive": remotive,
    "remoteok": remoteok,
    "himalayas": himalayas,
    "jobicy": jobicy,
    "weworkremotely": weworkremotely,
}

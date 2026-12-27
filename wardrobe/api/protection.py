"""There is no login, so other websites must not reach this server through the user's browser."""
import os
from ipaddress import ip_address
from urllib.parse import urlsplit

from fastapi import Request

# Only a device in the home network can have these names, nobody can buy them. More: CLOSETLENS_HOSTS=name1,name2
HOME_ENDINGS = (".local", ".lan", ".home.arpa", ".internal", ".fritz.box")


def is_home_address(host: str) -> bool:
    """Whether a Host header is an IP address or a name from the home network.

    A website can point its own domain at this computer after the page has loaded (DNS rebinding). The browser then
    takes our answers for its own, but it still sends the foreign name along.
    """
    name = urlsplit(f"//{host}").hostname or ""  # without the port
    try:
        ip_address(name)
        return True
    except ValueError:
        allowed = os.environ.get("CLOSETLENS_HOSTS", "").lower().replace(" ", "").split(",")
        return "." not in name or name.endswith(HOME_ENDINGS) or name in allowed


def reason_to_refuse(request: Request) -> str | None:
    host = request.headers.get("host", "")
    try:
        if not is_home_address(host):
            return ("Unter diesem Namen kenne ich mich nicht. Öffne mich über die IP-Adresse des Computers "
                    "oder trag den Namen dort in CLOSETLENS_HOSTS ein.")
        origin = request.headers.get("origin")  # browsers always add it to a form from somewhere else
        if request.method == "POST" and origin and urlsplit(origin).netloc != host:
            return "Formulare von anderen Webseiten nehme ich nicht an."
    except ValueError:  # urlsplit cannot read the address, for example "[1"
        return "Diese Adresse kann ich nicht lesen."
    return None

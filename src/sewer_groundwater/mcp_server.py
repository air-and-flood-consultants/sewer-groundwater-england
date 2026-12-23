"""An MCP server, so an AI assistant can ask the same questions: sewer-groundwater-mcp"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import __version__, tool

server = MCPServer(
    "sewer-groundwater-england",
    version=__version__,
    instructions="Says whether a storm overflow in England fills with groundwater or with rain, from the open record of spills and boreholes. "
    "Never guess a postcode, a place or an overflow: ask. When several match, show the list and ask which. Pass on the note with every answer: a spill goes to a river, "
    "stream, the sea or the ground and is not sewage in homes, the record is not a finding about a company or a village, and it does not replace a drainage survey. "
    "Name a borehole or a level only where the answer has one: for most overflows none held up. The levels are a record of past spills that did not work as a forecast in our test: "
    "say so (how_sure), and never give one as a trigger or a warning level. Pass on any warning.",
)


def _told(ask, *args, **more) -> dict:
    """The answer, or the reason there is none in words the assistant can pass on."""
    try:
        return ask(*args, **more)
    except ValueError as e:  # NotFound is one too
        raise ToolError(str(e)) from e


@server.tool()
def overflows_near(place: str, km: float = 5.0) -> dict:
    """Storm overflows within km of an English postcode, a place name ("Hambledon, Hampshire") or "latitude, longitude": how each behaves (groundwater, mixed,
    rain, not clear, hardly spills, no working record), the evidence and any warning. Where one borehole holds up in every winter: that borehole, the
    lowest and highest level at which a long spill began on record, and its reading now. Elsewhere "no_borehole" says why none is named."""
    return _told(tool.near, place, km)


@server.tool()
def one_overflow(number_or_name: str) -> dict:
    """One storm overflow by its number (SWS00478) or name: the evidence, any warning and each long spill on record. Where one borehole holds up in every
    winter: that borehole, the lowest and highest level at which a long spill began on record, and its reading now if the live service answers. Elsewhere "no_borehole" says why."""
    return _told(tool.overflow, number_or_name)


@server.tool()
def council_overflows(council: str) -> dict:
    """The overflows in an English county or unitary council's area (the lead local flood authority) whose long spills go with groundwater, longest first."""
    return _told(tool.council, council)


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()

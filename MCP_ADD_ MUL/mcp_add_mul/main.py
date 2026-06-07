#!/usr/bin/env python3
"""
Fast MCP Server for Mathematical Operations

This MCP server provides tools for:
- Addition
- Subtraction
- Multiplication
- Division
- Power calculations
- Average calculations
- Modulo operations
"""

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

# Initialize FastMCP server
# For local development we disable strict DNS rebinding/origin checks so
# browser clients with different Origins can connect to the SSE endpoint.
mcp = FastMCP(
    "math-mcp",
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


@mcp.tool()
def add(*numbers: float) -> float:
    """
    Add multiple numbers together.

    Example:
        add(2, 3, 5) -> 10
    """
    if not numbers:
        raise ValueError("At least one number is required")
    return sum(numbers)


@mcp.tool()
def subtract(a: float, b: float) -> float:
    """
    Subtract one number from another.

    Example:
        subtract(10, 3) -> 7
    """
    return a - b


@mcp.tool()
def multiply(*numbers: float) -> float:
    """
    Multiply multiple numbers together.

    Example:
        multiply(2, 3, 5) -> 30
    """
    if not numbers:
        raise ValueError("At least one number is required")

    result = 1.0
    for num in numbers:
        result *= num

    return result


@mcp.tool()
def divide(a: float, b: float) -> float:
    """
    Divide one number by another.

    Example:
        divide(10, 2) -> 5.0
    """
    if b == 0:
        raise ValueError("Cannot divide by zero")

    return a / b


@mcp.tool()
def power(base: float, exponent: float) -> float:
    """
    Calculate base raised to the power of exponent.

    Example:
        power(2, 3) -> 8
    """
    return base ** exponent


@mcp.tool()
def average(*numbers: float) -> float:
    """
    Calculate the arithmetic mean.

    Example:
        average(2, 4, 6) -> 4.0
    """
    if not numbers:
        raise ValueError("At least one number is required")

    return sum(numbers) / len(numbers)


@mcp.tool()
def modulo(a: float, b: float) -> float:
    """
   git Calculate the remainder of a divided by b.

    Example:
        modulo(10, 3) -> 1
    """
    if b == 0:
        raise ValueError("Cannot perform modulo with divisor of zero")

    return a % b

def main(transport: str | None = None, mount_path: str | None = None, **kwargs):
    """Run the MCP server.

    For `sse` transport we wrap the MCP-provided Starlette app with a
    lightweight Starlette app that enables CORS so browsers can perform
    preflight requests (OPTIONS) to the SSE endpoint.
    """
    # Default behaviour: delegate to FastMCP.run for stdio and streamable-http
    if transport is None or transport != "sse":
        if transport is not None:
            mcp.run(transport=transport, **kwargs)
        else:
            mcp.run(**kwargs)
        return

    # For SSE, build a Starlette app that mounts the MCP SSE app and adds CORS
    from starlette.applications import Starlette
    from starlette.middleware.cors import CORSMiddleware
    import uvicorn

    # Create the MCP Starlette app for SSE transport
    mcp_starlette = mcp.sse_app(mount_path)

    # Create a wrapper Starlette app and enable permissive CORS for SSE clients
    app = Starlette(debug=mcp.settings.debug)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        allow_credentials=True,
    )

    # Mount the MCP app at the configured mount path (use '/' when not provided)
    mount_at = mount_path or mcp.settings.mount_path or "/"
    # Ensure mount path does not end with a trailing slash unless it's root
    if mount_at != "/" and mount_at.endswith("/"):
        mount_at = mount_at[:-1]

    app.mount(mount_at, mcp_starlette)

    # Run Uvicorn with the wrapper app
    uvicorn.run(app, host=mcp.settings.host, port=mcp.settings.port, log_level=mcp.settings.log_level.lower())


if __name__ == "__main__":
    import sys

    # If this module is being served by an external Uvicorn process, avoid
    # starting a nested Uvicorn instance which would attempt to bind the same
    # port and fail. Outer Uvicorn will serve the module-level `app` below.
    if "uvicorn" not in sys.modules:
        main(transport="sse")


# Module-level ASGI `app` so tools like `uv run main.py` or `uvicorn main:app`
# can serve the MCP SSE application directly. This wrapper enables CORS so
# browsers can perform OPTIONS preflight requests.
from starlette.applications import Starlette as _Starlette
from starlette.middleware.cors import CORSMiddleware as _CORSMiddleware

_mcp_starlette = mcp.sse_app(None)
_app = _Starlette(debug=mcp.settings.debug)
_app.add_middleware(
    _CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    allow_credentials=True,
)
_mount_at = mcp.settings.mount_path or "/"
if _mount_at != "/" and _mount_at.endswith("/"):
    _mount_at = _mount_at[:-1]
_app.mount(_mount_at, _mcp_starlette)

# Export the ASGI app as `app` for external servers to pick up
app = _app
    
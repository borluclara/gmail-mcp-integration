"""
MCP (Model Context Protocol) implementation with JSON-RPC 2.0 protocol.
This module handles the proper MCP initialization and JSON-RPC communication.
"""

import asyncio
import json
import logging
import sys
from typing import Any, Dict, List, Optional, Union
from datetime import datetime

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool, 
    CallToolResult, 
    ListToolsResult, 
    TextContent,
    InitializeResult,
    ServerCapabilities,
    Implementation
)
from mcp.server.models import InitializationOptions

logger = logging.getLogger(__name__)

class MCPServer:
    """MCP Server with proper JSON-RPC 2.0 protocol implementation."""
    
    def __init__(self, name: str = "gmail-mcp-server", version: str = "1.0.0"):
        self.name = name
        self.version = version
        self.server = Server(name)
        self.tools_registry = {}
        self.setup_base_handlers()
    
    def setup_base_handlers(self):
        """Setup base MCP protocol handlers."""
        
        # Initialize handler
        @self.server.request_handler("initialize")
        async def handle_initialize(params: Dict[str, Any]) -> InitializeResult:
            """Handle MCP initialization request."""
            logger.info(f"Initializing MCP server: {self.name}")
            
            return InitializeResult(
                protocolVersion="2024-11-05",  # MCP protocol version
                capabilities=ServerCapabilities(
                    tools={}  # We support tools
                ),
                serverInfo=Implementation(
                    name=self.name,
                    version=self.version
                )
            )
        
        # List tools handler
        @self.server.list_tools()
        async def handle_list_tools() -> ListToolsResult:
            """List all available tools."""
            tools = list(self.tools_registry.values())
            logger.info(f"Listing {len(tools)} available tools")
            return ListToolsResult(tools=tools)
        
        # Call tool handler
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
            """Handle tool execution requests."""
            logger.info(f"Calling tool: {name} with arguments: {arguments}")
            
            if name not in self.tools_registry:
                error_msg = f"Unknown tool: {name}"
                logger.error(error_msg)
                return CallToolResult(
                    content=[TextContent(type="text", text=error_msg)],
                    isError=True
                )
            
            try:
                # Execute the tool
                result = await self._execute_tool(name, arguments)
                return result
            except Exception as e:
                error_msg = f"Error executing tool {name}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                return CallToolResult(
                    content=[TextContent(type="text", text=error_msg)],
                    isError=True
                )
    
    def register_tool(self, tool: Tool, handler_func):
        """Register a tool with its handler function."""
        self.tools_registry[tool.name] = tool
        setattr(self, f"_handle_{tool.name}", handler_func)
        logger.info(f"Registered tool: {tool.name}")
    
    async def _execute_tool(self, name: str, arguments: Dict[str, Any]) -> CallToolResult:
        """Execute a registered tool."""
        handler_name = f"_handle_{name}"
        if hasattr(self, handler_name):
            handler = getattr(self, handler_name)
            return await handler(arguments)
        else:
            raise ValueError(f"No handler found for tool: {name}")
    
    async def run_stdio(self):
        """Run the server using stdio transport."""
        logger.info(f"Starting MCP server '{self.name}' with stdio transport")
        
        # Use MCP's stdio server
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name=self.name,
                    server_version=self.version
                )
            )

# JSON-RPC 2.0 Protocol Utilities

class JSONRPCRequest:
    """JSON-RPC 2.0 Request structure."""
    
    def __init__(self, method: str, params: Any = None, id: Union[str, int, None] = None):
        self.jsonrpc = "2.0"
        self.method = method
        self.params = params
        self.id = id
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "jsonrpc": self.jsonrpc,
            "method": self.method
        }
        if self.params is not None:
            result["params"] = self.params
        if self.id is not None:
            result["id"] = self.id
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'JSONRPCRequest':
        return cls(
            method=data["method"],
            params=data.get("params"),
            id=data.get("id")
        )

class JSONRPCResponse:
    """JSON-RPC 2.0 Response structure."""
    
    def __init__(self, result: Any = None, error: Dict[str, Any] = None, id: Union[str, int, None] = None):
        self.jsonrpc = "2.0"
        self.result = result
        self.error = error
        self.id = id
    
    def to_dict(self) -> Dict[str, Any]:
        response = {"jsonrpc": self.jsonrpc, "id": self.id}
        if self.error:
            response["error"] = self.error
        else:
            response["result"] = self.result
        return response
    
    @classmethod
    def success(cls, result: Any, id: Union[str, int, None] = None) -> 'JSONRPCResponse':
        return cls(result=result, id=id)
    
    @classmethod
    def error(cls, code: int, message: str, data: Any = None, id: Union[str, int, None] = None) -> 'JSONRPCResponse':
        error = {"code": code, "message": message}
        if data is not None:
            error["data"] = data
        return cls(error=error, id=id)

class JSONRPCProtocol:
    """JSON-RPC 2.0 Protocol handler."""
    
    @staticmethod
    def parse_request(data: Union[str, bytes]) -> JSONRPCRequest:
        """Parse a JSON-RPC request from string or bytes."""
        if isinstance(data, bytes):
            data = data.decode('utf-8')
        
        try:
            json_data = json.loads(data)
            return JSONRPCRequest.from_dict(json_data)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}")
        except KeyError as e:
            raise ValueError(f"Missing required field: {e}")
    
    @staticmethod
    def format_response(response: JSONRPCResponse) -> str:
        """Format a JSON-RPC response as JSON string."""
        return json.dumps(response.to_dict(), ensure_ascii=False, separators=(',', ':'))
    
    @staticmethod
    def create_error_response(code: int, message: str, id: Union[str, int, None] = None) -> str:
        """Create a formatted error response."""
        response = JSONRPCResponse.error(code, message, id=id)
        return JSONRPCProtocol.format_response(response)

# Common JSON-RPC error codes
class JSONRPCErrorCodes:
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
    SERVER_ERROR_START = -32099
    SERVER_ERROR_END = -32000

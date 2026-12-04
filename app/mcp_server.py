from mcp.server.mcpserver import MCPServer

from app.tools import find_vacancies, get_vacancy_details

mcp = MCPServer("CareerPilot")
mcp.add_tool(find_vacancies)
mcp.add_tool(get_vacancy_details)

if __name__ == "__main__":
    mcp.run()   
from app.tools.resilience import ToolPolicy

DEFAULT_POLICY = ToolPolicy()                          # safe defaults for any new tool

POLICIES: dict[str, ToolPolicy] = {
    "web_search": ToolPolicy(
        timeout_s=20, max_attempts=2, max_concurrent=3, max_output_chars=5000,
        unavailable_msg=("SEARCH_UNAVAILABLE: web search failed. Do not call "
                         "web_search again. Use only the provided documents and "
                         "state that external verification was not possible."),
    )
}

def get_policy(tool_name: str) -> ToolPolicy:
    return POLICIES.get(tool_name, DEFAULT_POLICY)
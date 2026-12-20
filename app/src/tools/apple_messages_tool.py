from src.integrations.apple_messages_search import AppleMessagesSearch, AppleMessagesSearchError

class AppleMessagesSearchTool:
    def __init__(self, searcher=None): self.searcher = searcher or AppleMessagesSearch()
    def definition(self):
        return {"type":"function","function":{"name":"apple_messages_search","description":"Read-only search of local Apple Messages by contact, keyword, or inclusive YYYY-MM-DD dates.","parameters":{"type":"object","properties":{"contact":{"type":"string"},"keyword":{"type":"string"},"start_date":{"type":"string"},"end_date":{"type":"string"},"max_results":{"type":"integer"}}}}}
    def execute(self, arguments):
        try: found=self.searcher.search(contact=arguments.get("contact"),query=arguments.get("keyword"),start_date=arguments.get("start_date"),end_date=arguments.get("end_date"),limit=arguments.get("max_results",5))
        except (ValueError,AppleMessagesSearchError) as exc: return {"error":str(exc)}
        return {"messages":found["messages"],"summary":"\n".join(f"{m['date']} | {m['contact']}: {m['text']}" for m in found["messages"]) or "No Messages matched those filters."}

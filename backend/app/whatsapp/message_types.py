from typing import Any, Dict, List, Optional


class WhatsAppButton:
    def __init__(self, button_id: str, title: str):
        self.id = button_id
        self.title = title

    def to_dict(self) -> Dict[str, Any]:
        return {"type": "reply", "reply": {"id": self.id, "title": self.title}}


class WhatsAppListSection:
    def __init__(self, title: str, rows: List[Dict[str, Any]]):
        self.title = title
        self.rows = rows

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "rows": [
                {"id": row["id"], "title": row["title"], "description": row.get("description", "")}
                for row in self.rows
            ],
        }


class WhatsAppList:
    def __init__(self, header: str, body: str, button_label: str, sections: List[WhatsAppListSection]):
        self.header = header
        self.body = body
        self.button_label = button_label
        self.sections = sections

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "list",
            "header": {"type": "text", "text": self.header},
            "body": {"text": self.body},
            "action": {
                "button": self.button_label,
                "sections": [s.to_dict() for s in self.sections],
            },
        }

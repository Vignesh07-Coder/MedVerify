from __future__ import annotations

from app.models.response import BotResponse
from app.models.session import SessionState
from app.flows.base import BaseFlow


class ReportFlow(BaseFlow):
    name = "report"

    def handle(self, text: str, session: SessionState) -> BotResponse:
        data = self.flow_bucket(session)

        if session.step == 1:
            data["report_raw"] = text.strip()
            session.step = 2
            if session.data.get("ocr_text"):
                data["report_raw"] = session.data["ocr_text"]
            return self.ask(
                "Report received. I extracted the available text and saved it to the case. "
                "Please type any important context, diagnoses, or questions for the report."
            )

        if session.step == 2:
            data["report_notes"] = text.strip()
            session.flow = "completed"
            session.step = 0

            return BotResponse(
                response_type="text",
                message=(
                    "I have saved the report and your notes for clinician review.\n\n"
                    "For urgent findings, contact a doctor or emergency services."
                ),
                next_flow="completed",
            )

        session.step = 1
        return self.ask("Please upload a photo, PDF, or text from the report.")
import unittest
from unittest.mock import patch

from app import ai_service
from app import prompts, repos
from app.routers.suggestions import create_steps


class SuggestionStepsS3Tests(unittest.TestCase):
    session = {
        "chosen_action": "",
        "energy_level": "",
        "available_time": "",
        "mood": "",
    }

    def test_ai_not_configured_fallback_logs_zero_tokens(self):
        stored = {
            "id": 1,
            "session_id": 7,
            "action_title": "整理文件",
            "title": "先打开文件夹",
            "done_when": "文件夹已打开",
            "minutes": 5,
            "status": "pending",
        }
        with patch("app.routers.suggestions.repos.get_session", return_value=self.session), \
             patch("app.routers.suggestions.repos.list_steps", side_effect=[[], [stored]]), \
             patch("app.routers.suggestions.repos.get_profile", return_value=None), \
             patch("app.routers.suggestions.repos.get_active_stage", return_value=None), \
             patch("app.routers.suggestions.repos.list_todos", return_value=[]), \
             patch("app.routers.suggestions.ai_service.generate_steps",
                   side_effect=ai_service.AINotConfiguredError("missing")), \
             patch("app.routers.suggestions.repos.replace_steps"), \
             patch("app.routers.suggestions.repos.create_ai_call") as log:
            result = create_steps(7, "整理文件")

        self.assertEqual(result["steps"], [stored])
        self.assertEqual(log.call_args.kwargs["prompt_tokens"], 0)
        self.assertEqual(log.call_args.kwargs["completion_tokens"], 0)

    def test_existing_action_is_read_without_regeneration(self):
        existing = [{"id": 2, "action_title": "整理文件", "status": "done"}]
        with patch("app.routers.suggestions.repos.get_session", return_value=self.session), \
             patch("app.routers.suggestions.repos.list_steps", return_value=existing), \
             patch("app.routers.suggestions.ai_service.generate_steps") as generate, \
             patch("app.routers.suggestions.repos.replace_steps"):
            result = create_steps(7, "整理文件")

        self.assertEqual(result, {"steps": existing})
        generate.assert_not_called()

    def test_todo_note_and_id_are_kept_in_prompt_material(self):
        rendered = prompts.render_todos([{
            "id": 12,
            "priority": "高",
            "category": "个人发展",
            "estimated_minutes": 30,
            "title": "整理作品集",
            "note": "先补齐最近项目截图",
        }])
        self.assertIn("待办ID:12", rendered)
        self.assertIn("先补齐最近项目截图", rendered)

    def test_duplicate_completion_returns_existing_record(self):
        class Cursor:
            def __init__(self, row=None, lastrowid=None):
                self.row = row
                self.lastrowid = lastrowid

            def fetchone(self):
                return self.row

        class Conn:
            rows = []
            inserts = 0

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def execute(self, sql, params=()):
                if "WHERE session_id" in sql:
                    row = next((row for row in self.rows
                                if row["session_id"] == params[0]
                                and row["action_title"] == params[1]), None)
                    return Cursor(row)
                if sql.startswith("INSERT INTO completions"):
                    self.inserts += 1
                    row = {"id": self.inserts, "session_id": params[0],
                           "action_title": params[1], "category": params[2]}
                    self.rows.append(row)
                    return Cursor(lastrowid=self.inserts)
                if "WHERE id" in sql:
                    return Cursor(self.rows[-1])
                return Cursor()

        conn = Conn()
        with patch("app.repos.get_conn", return_value=conn):
            first = repos.create_completion(4, "整理作品集", "个人发展")
            second = repos.create_completion(4, "整理作品集", "个人发展")
        self.assertEqual(first, second)
        self.assertEqual(conn.inserts, 1)


if __name__ == "__main__":
    unittest.main()

import unittest

from core.business.startup_toolkit import (
    build_customer_interview_questions,
    build_launch_plan,
    build_offer_statement,
    build_startup_roadmap,
    calculate_unit_economics,
    calculate_validation_score,
    get_startup_tools,
    normalize_startup_stage,
    recommended_tool_slug,
    roadmap_progress,
)


class StartupToolkitTests(unittest.TestCase):
    def test_tool_actions_have_clear_labels_and_guided_prompts(self):
        tools = get_startup_tools()
        self.assertEqual(len(tools), 4)
        self.assertTrue(all(item.action_label for item in tools))
        self.assertTrue(
            all(item.guided_prompt.startswith("[AURA GUIDED ACTION") for item in tools)
        )

    def test_stage_normalization_and_recommendation(self):
        self.assertEqual(normalize_startup_stage("Building something"), "build")
        self.assertEqual(recommended_tool_slug("Building something"), "offer_builder")
        self.assertEqual(normalize_startup_stage("unknown legacy label"), "explore")

    def test_roadmap_changes_first_task_for_user_without_idea(self):
        roadmap = build_startup_roadmap({"has_business_idea": False})
        self.assertEqual(len(roadmap), 6)
        self.assertIn("Choose one customer problem", roadmap[0].title)
        self.assertEqual(roadmap[-1].phase, "Grow")

    def test_roadmap_progress_ignores_unknown_task_ids(self):
        roadmap = build_startup_roadmap({"has_business_idea": True})
        completed, total, percent = roadmap_progress(
            [roadmap[0].task_id, roadmap[1].task_id, "not_real"],
            roadmap,
        )
        self.assertEqual((completed, total, percent), (2, 6, 33))

    def test_validation_score_has_stable_band_and_action(self):
        result = calculate_validation_score(
            problem_clarity=4,
            customer_clarity=4,
            urgency=3,
            willingness_to_pay=3,
            customer_access=4,
        )
        self.assertEqual(result.score, 72)
        self.assertEqual(result.band, "Promising")
        self.assertIn("paid version", result.next_action)

    def test_validation_score_rejects_out_of_range_values(self):
        with self.assertRaises(ValueError):
            calculate_validation_score(
                problem_clarity=0,
                customer_clarity=4,
                urgency=3,
                willingness_to_pay=3,
                customer_access=4,
            )

    def test_customer_interview_guide_is_specific_and_non_empty(self):
        questions = build_customer_interview_questions(
            "a bookkeeping service",
            "small retailers",
        )
        self.assertEqual(len(questions), 7)
        self.assertTrue(all(question.endswith("?") for question in questions))
        self.assertIn("small retailers", questions[0])

    def test_offer_builder_normalizes_whitespace(self):
        statement = build_offer_statement(
            target_customer="  small   retailers ",
            problem="manual stock tracking",
            solution="a simple mobile inventory service",
            outcome="reduce stock-outs",
        )
        self.assertEqual(
            statement,
            (
                "We help small retailers who struggle with manual stock "
                "tracking to reduce stock-outs through a simple mobile "
                "inventory service."
            ),
        )

    def test_unit_economics_calculates_margin_break_even_and_profit(self):
        result = calculate_unit_economics(
            selling_price=50,
            variable_cost=20,
            monthly_fixed_cost=300,
            expected_monthly_sales=20,
        )
        self.assertEqual(result.contribution_per_sale, 30)
        self.assertEqual(result.gross_margin_percent, 60)
        self.assertEqual(result.break_even_units, 10)
        self.assertEqual(result.expected_monthly_profit, 300)

    def test_unit_economics_marks_non_contributing_offer(self):
        result = calculate_unit_economics(
            selling_price=20,
            variable_cost=25,
            monthly_fixed_cost=100,
            expected_monthly_sales=10,
        )
        self.assertIsNone(result.break_even_units)
        self.assertLess(result.expected_monthly_profit, 0)

    def test_launch_plan_has_measurable_weekly_schedule(self):
        plan = build_launch_plan(
            goal="Win the first three paying customers",
            audience="restaurant owners",
            channel="direct messages",
            weekly_outreach=15,
            weeks=4,
        )
        self.assertEqual(plan.total_planned_outreach, 60)
        self.assertEqual(len(plan.schedule), 4)
        self.assertIn("15 restaurant owners", plan.schedule[0].actions[0])
        self.assertEqual(plan.schedule[-1].focus, "Review and decide")

    def test_launch_plan_rejects_invalid_duration(self):
        with self.assertRaises(ValueError):
            build_launch_plan(
                goal="Get customers",
                audience="shops",
                channel="calls",
                weekly_outreach=10,
                weeks=13,
            )


if __name__ == "__main__":
    unittest.main()

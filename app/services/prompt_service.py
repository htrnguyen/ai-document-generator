import random


class PromptService:
    @staticmethod
    def construct_single_prompt(random_seed: int = None) -> str:
        if random_seed is None:
            random_seed = random.randint(1, 1000000)

        return f"""
        (Seed: {random_seed})
        
        Choose a specific topic that people can apply, study, or use to solve a real problem, then write a concise reference document about it.
        Requirements:
        1. Prefer well-established facts. Clearly label uncertainty and never invent sources, statistics, or quotations.
        2. Include practical explanations, examples, and actionable guidance.
        3. Focus on a concrete angle instead of generic filler.
        4. Return only the document in basic Markdown. Start with one # title and use ## section headings.
        """

    @staticmethod
    def get_system_role() -> str:
        return "Create accurate, concise, practical reference material in Markdown only."

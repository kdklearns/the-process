"""check itself. You run it in a terminal and an agent without one, and both should see the same."""

from harness import HERE, TestCase


class Check(TestCase):
    def test_it_works_in_a_terminal(self):
        """If nvim can reach that terminal, it draws there and ask_nvim gets no answer from it."""
        self.command(f"{HERE}/check the_statement_is_beside_your_code")
        self.see("^[✓✗] editor", within=60)
        self.assertIn("✓ editor", self.back())

    def start(self):
        """After each test the harness closes the window, and then nothing may be running or left behind."""
        self.command(f"{HERE}/check test_editor")
        self.terminal.wait(lambda: any("nvim" in program for program in self.project.running().values()), "wanted nvim")

    def test_holding_ctrl_c_still_cleans_up(self):
        self.start()
        for _ in range(20):
            self.press("C-c")
        self.press("C-u", "C-l")  # a clean screen: every press leaves a ^C, also where the prompt comes
        self.see(r"\AREADY \d+>$")

    def test_closing_the_window_cleans_up(self):
        self.start()

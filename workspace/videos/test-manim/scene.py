from manim import *

class SathiExplainer(Scene):
    def construct(self):
        title = Text("AI Explainer", font_size=44)
        self.play(Write(title))
        self.wait(2)

import copy
import json
import unittest
from pathlib import Path

from studio.production.contract import validate_episode, validate_transition


def package_fixture():
    narration = ("Milo drops the ball. Nova expects it to bounce forever. "
                 "They watch each bounce get smaller. The floor warms slightly. "
                 "The ball transfers energy into sound and heat. Now they understand.")
    beats = [
        {"id": "b1", "purpose": "hook", "narration_line": "Milo drops the ball.",
         "audience_question": "Will it bounce?", "actor_intention": "surprise Nova",
         "action": "drop the ball", "visual_proof": "Ball hits floor and rebounds",
         "change_by_end": "Ball is airborne", "claim_ids": ["claim-1"], "shot_ids": ["s1"]},
        {"id": "b2", "purpose": "setup", "narration_line": "Nova expects it to bounce forever.",
         "audience_question": "Will the bounce last?", "actor_intention": "make a prediction",
         "action": "point to the ball", "visual_proof": "Nova gestures to a high rebound",
         "change_by_end": "Prediction is established", "claim_ids": ["claim-1"], "shot_ids": ["s2"]},
        {"id": "b3", "purpose": "escalation", "narration_line": "They watch each bounce get smaller.",
         "audience_question": "Why are peaks shrinking?", "actor_intention": "compare the arcs",
         "action": "track three bounces", "visual_proof": "Three arcs visibly shrink",
         "change_by_end": "Pattern is undeniable", "claim_ids": ["claim-1"], "shot_ids": ["s3"]},
        {"id": "b4", "purpose": "reveal", "narration_line": "The ball transfers energy into sound and heat.",
         "audience_question": "Where did energy go?", "actor_intention": "reveal the mechanism",
         "action": "show sound waves and warmth", "visual_proof": "Sound rings and thermal glow leave contact",
         "change_by_end": "Energy transfer is visible", "claim_ids": ["claim-1"], "shot_ids": ["s4"]},
        {"id": "b5", "purpose": "payoff", "narration_line": "Now they understand.",
         "audience_question": "What should we remember?", "actor_intention": "share the insight",
         "action": "catch the rolling ball", "visual_proof": "Milo and Nova react to the final low bounce",
         "change_by_end": "The cause is understood", "claim_ids": ["claim-1"], "shot_ids": ["s5"]},
    ]
    shots = [
        {"id": f"s{i}", "beat_id": f"b{i}", "start_frame": 1 + (i - 1) * 72,
         "end_frame": 1 + i * 72, "camera_intent": "follow cause and effect",
         "focus_target": "ball", "blocking_action": "actor demonstrates the beat",
         "physics_model": "damped bounce energy transfer",
         "asset_refs": ["milo@1.0", "ball@1.0"]}
        for i in range(1, 6)
    ]
    return {
        "schema_version": "1.0", "episode_id": "pilot-bounce-001",
        "topic": "Why bounces shrink", "target_audience": "people with no physics background",
        "target_runtime_seconds": 15, "fps": 24,
        "assets": [
            {"asset_id": "milo", "version": "1.0", "kind": "character"},
            {"asset_id": "ball", "version": "1.0", "kind": "prop"},
        ],
        "science": {
            "learning_objective": "Explain why a bouncing ball loses mechanical energy",
            "claims": [{
                "id": "claim-1",
                "text": "Each bounce is lower because some mechanical energy transfers to surroundings",
                "source_ids": ["src1", "src2"],
                "caveat": "Simplified demonstration; energy is conserved overall",
            }],
            "sources": [
                {"id": "src1", "title": "Physics Classroom energy transformations",
                 "url": "https://www.physicsclassroom.com/class/energy/Lesson-1/Transformation-of-Energy"},
                {"id": "src2", "title": "OpenStax conservation of energy",
                 "url": "https://openstax.org/books/university-physics-volume-1/pages/8-4-conservation-of-energy"},
            ],
        },
        "editorial": {"narration": narration, "beats": beats},
        "cast": [{"asset_id": "milo", "version": "1.0", "role": "lead"}],
        "shots": shots,
    }


class ProductionContractTests(unittest.TestCase):
    def test_canonical_bouncing_ball_example_passes(self):
        path = Path(__file__).parents[1] / "studio" / "production" / "examples" / "bouncing_ball.episode.json"
        package = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(validate_episode(package), [])

    def test_valid_package_passes(self):
        self.assertEqual(validate_episode(package_fixture()), [])

    def test_validation_does_not_mutate_package(self):
        data = package_fixture()
        before = copy.deepcopy(data)
        validate_episode(data)
        self.assertEqual(data, before)

    def test_sources_must_be_independent_domains(self):
        data = package_fixture()
        data["science"]["sources"][1]["url"] = "https://www.physicsclassroom.com/another"
        self.assertTrue(any("two distinct HTTPS domains" in e for e in validate_episode(data)))

    def test_narration_beat_must_be_exact_excerpt(self):
        data = package_fixture()
        data["editorial"]["beats"][2]["narration_line"] = "Not in narration."
        self.assertTrue(any("excerpt narration" in e for e in validate_episode(data)))

    def test_shots_cannot_overlap_or_have_gaps(self):
        data = package_fixture()
        data["shots"][1]["start_frame"] = 75
        self.assertTrue(any("gaps/overlaps" in e for e in validate_episode(data)))

    def test_visual_proof_is_required(self):
        data = package_fixture()
        data["editorial"]["beats"][0]["visual_proof"] = ""
        self.assertTrue(any("visual_proof" in e for e in validate_episode(data)))

    def test_story_requires_hook_reveal_and_payoff(self):
        data = package_fixture()
        data["editorial"]["beats"][0]["purpose"] = "setup"
        self.assertTrue(any("hook, reveal, and payoff" in e for e in validate_episode(data)))

    def test_shot_total_must_match_episode_runtime(self):
        data = package_fixture()
        data["target_runtime_seconds"] = 16
        self.assertTrue(any("shot coverage ends" in e for e in validate_episode(data)))

    def test_shot_asset_versions_must_exist(self):
        data = package_fixture()
        data["shots"][0]["asset_refs"][1] = "ball@9.9"
        self.assertTrue(any("unknown asset/version" in e for e in validate_episode(data)))

    def test_cast_asset_version_must_exist(self):
        data = package_fixture()
        data["cast"][0]["version"] = "9.9"
        self.assertTrue(any("unknown asset or version" in e for e in validate_episode(data)))

    def test_duplicate_source_ids_fail(self):
        data = package_fixture()
        data["science"]["sources"][1]["id"] = "src1"
        self.assertTrue(any("source ID" in e for e in validate_episode(data)))

    def test_non_finite_runtime_fails(self):
        data = package_fixture()
        data["target_runtime_seconds"] = float("nan")
        self.assertTrue(any("finite number" in e for e in validate_episode(data)))

    def test_non_object_root_fails_cleanly(self):
        self.assertTrue(validate_episode([]))


    def test_malformed_shot_beat_reference_fails_cleanly(self):
        data = package_fixture()
        data["shots"][0]["beat_id"] = []
        self.assertTrue(validate_episode(data))

    def test_malformed_beat_shot_references_fail_cleanly(self):
        data = package_fixture()
        data["editorial"]["beats"][0]["shot_ids"] = None
        self.assertTrue(validate_episode(data))


    def test_every_beat_must_reference_known_science_claims(self):
        data = package_fixture()
        data["editorial"]["beats"][0]["claim_ids"] = ["claim-missing"]
        self.assertTrue(any("unknown science claim" in e for e in validate_episode(data)))

    def test_stage_transition_is_explicit(self):
        validate_transition("storyboard", "animatic")
        with self.assertRaises(ValueError):
            validate_transition("research", "lighting")


if __name__ == "__main__":
    unittest.main()

import unittest
from pathlib import Path
import json
from studio.production.contract import validate_episode, validate_transition

def package_fixture():
    narration = ("Milo drops the ball. Nova expects it to bounce forever. "
                 "They watch each bounce get smaller. The floor warms slightly. "
                 "The ball transfers energy into sound and heat. Now they understand.")
    beats = [
        {"id":"b1","purpose":"hook","narration_line":"Milo drops the ball.","audience_question":"Will it bounce?","actor_intention":"surprise Nova","action":"drop the ball","visual_proof":"Ball hits floor and rebounds","change_by_end":"Ball is airborne","shot_ids":["s1"]},
        {"id":"b2","purpose":"setup","narration_line":"Nova expects it to bounce forever.","audience_question":"Will the bounce last?","actor_intention":"make a prediction","action":"point to the ball","visual_proof":"Nova gestures to a high rebound","change_by_end":"Prediction is established","shot_ids":["s2"]},
        {"id":"b3","purpose":"escalation","narration_line":"They watch each bounce get smaller.","audience_question":"Why are peaks shrinking?","actor_intention":"compare the arcs","action":"track three bounces","visual_proof":"Three arcs visibly shrink","change_by_end":"Pattern is undeniable","shot_ids":["s3"]},
        {"id":"b4","purpose":"reveal","narration_line":"The ball transfers energy into sound and heat.","audience_question":"Where did energy go?","actor_intention":"reveal the mechanism","action":"show sound waves and warmth","visual_proof":"Sound rings and thermal glow leave contact","change_by_end":"Energy transfer is visible","shot_ids":["s4"]},
        {"id":"b5","purpose":"payoff","narration_line":"Now they understand.","audience_question":"What should we remember?","actor_intention":"share the insight","action":"catch the rolling ball","visual_proof":"Milo and Nova react to the final low bounce","change_by_end":"The cause is understood","shot_ids":["s5"]},
    ]
    shots = [
        {"id":f"s{i}","beat_id":f"b{i}","start_frame":1+(i-1)*48,"end_frame":1+i*48,
         "camera_intent":"follow cause and effect","focus_target":"ball",
         "blocking_action":"actor demonstrates the beat","physics_model":"damped bounce energy transfer",
         "asset_refs":["milo@1.0","ball@1.0"]}
        for i in range(1,6)
    ]
    return {
        "schema_version":"1.0","episode_id":"pilot-bounce-001","topic":"Why bounces shrink",
        "target_audience":"people with no physics background","target_runtime_seconds":40,
        "science":{"learning_objective":"Explain why a bouncing ball loses mechanical energy",
          "claims":[{"text":"Each bounce is lower because some mechanical energy transfers to surroundings",
                     "source_ids":["src1","src2"],"caveat":"Simplified demonstration; energy is conserved overall"}],
          "sources":[{"id":"src1","url":"https://www.physicsclassroom.com/example"},
                     {"id":"src2","url":"https://www.openstax.org/example"}]},
        "editorial":{"narration":narration,"beats":beats},
        "cast":[{"asset_id":"milo-stickman","version":"1.0","role":"lead"}],"shots":shots
    }

class ProductionContractTests(unittest.TestCase):
    def test_canonical_bouncing_ball_example_passes(self):
        path = Path(__file__).parents[1] / "studio" / "production" / "examples" / "bouncing_ball.episode.json"
        package = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(validate_episode(package), [])

    def test_valid_package_passes(self):
        self.assertEqual(validate_episode(package_fixture()), [])
    def test_sources_must_be_independent_domains(self):
        data=package_fixture()
        data["science"]["sources"][1]["url"]="https://www.physicsclassroom.com/another"
        self.assertTrue(any("two distinct domains" in e for e in validate_episode(data)))
    def test_narration_beat_must_be_exact_excerpt(self):
        data=package_fixture()
        data["editorial"]["beats"][2]["narration_line"]="Not in narration."
        self.assertTrue(any("excerpt narration" in e for e in validate_episode(data)))
    def test_overlapping_shots_fail(self):
        data=package_fixture()
        data["shots"][1]["start_frame"]=40
        self.assertTrue(any("overlaps" in e for e in validate_episode(data)))
    def test_visual_proof_is_required(self):
        data=package_fixture()
        data["editorial"]["beats"][0]["visual_proof"]=""
        self.assertTrue(any("visual_proof" in e for e in validate_episode(data)))
    def test_stage_transition_is_explicit(self):
        validate_transition("storyboard","animatic")
        with self.assertRaises(ValueError):
            validate_transition("research","lighting")

if __name__ == "__main__":
    unittest.main()

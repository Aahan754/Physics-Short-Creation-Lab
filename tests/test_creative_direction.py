from studio.creative_direction import SHORTS_CREATIVE_DIRECTION


def test_creative_direction_requires_story_payoff_and_visual_proof():
    assert "COLD OPEN" in SHORTS_CREATIVE_DIRECTION
    assert "baseline → force / interaction → visible change" in SHORTS_CREATIVE_DIRECTION
    assert "PAYOFF / LOOP" in SHORTS_CREATIVE_DIRECTION


def test_creative_direction_prioritizes_beginner_comprehension_and_accuracy():
    assert "curious 12-year-old" in SHORTS_CREATIVE_DIRECTION
    assert "Never sacrifice scientific accuracy" in SHORTS_CREATIVE_DIRECTION


def test_creative_direction_is_original_not_creator_imitation():
    assert "without imitating any" in SHORTS_CREATIVE_DIRECTION
    assert "recognizable voice, character designs, scripts" in SHORTS_CREATIVE_DIRECTION

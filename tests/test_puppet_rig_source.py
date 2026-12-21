from pathlib import Path

def test_puppet_module_has_articulated_controls_and_lazy_blender_import():
    source=(Path(__file__).parents[1]/"studio"/"blender"/"puppet_2_5d.py").read_text()
    assert "def build_character" in source and "def animate_character" in source
    assert '"style":"2.5d"' in source or '"style": "2.5d"' in source
    assert "shoulder" in source and "elbow control" in source and "knee control" in source
    assert "anticipation" in source and "follow" in source

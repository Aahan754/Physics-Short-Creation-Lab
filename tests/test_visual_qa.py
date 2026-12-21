from PIL import Image
from studio.blender.visual_qa import inspect_sequence

def test_sequence_qa_detects_duplicate_frames_and_portrait(tmp_path):
    Image.new("RGB",(90,160),(80,90,100)).save(tmp_path/"frame_0001.png")
    Image.new("RGB",(90,160),(80,90,100)).save(tmp_path/"frame_0002.png")
    report=inspect_sequence(tmp_path,expected_width=90,expected_height=160)
    assert report["portrait"] is True and report["valid_frame_count"]==2
    assert any(issue["issue"]=="near_duplicate_frame" for issue in report["issues"])
    assert report["status"]=="warnings_review_required"

def test_sequence_qa_reports_bad_dimensions(tmp_path):
    Image.new("RGB",(160,90),(20,30,40)).save(tmp_path/"frame_0001.png")
    report=inspect_sequence(tmp_path,expected_width=90,expected_height=160)
    assert report["portrait"] is False
    assert report["status"]=="warnings_review_required"

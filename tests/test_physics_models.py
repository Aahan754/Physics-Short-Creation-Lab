import pytest
from studio.blender.physics_models import bounce_series,free_fall,gravitational_potential_energy,impulse,kinetic_energy,projectile_motion

def test_bounce_rebound_height_uses_squared_restitution():
    rows=bounce_series(2.0,0.8,bounces=2)["bounces"]
    assert rows[0]["next_peak_height_m"]==pytest.approx(1.28)
    assert rows[1]["next_peak_height_m"]==pytest.approx(0.8192)
    assert rows[0]["energy_retained_fraction"]==pytest.approx(0.64)

def test_perfectly_elastic_bounce_retains_height():
    rows=bounce_series(1.5,1.0,bounces=3)["bounces"]
    assert all(row["next_peak_height_m"]==pytest.approx(1.5) for row in rows)

def test_free_fall_velocity_and_ground_clamp():
    result=free_fall(1.0,1.0,fps=10)
    assert result["samples"][0]["height_m"]==1.0
    assert result["samples"][1]["velocity_m_s"]==pytest.approx(-0.981)
    assert result["samples"][-1]["height_m"]==0
    assert result["impact_time_s"] is not None

def test_projectile_range_and_peak():
    result=projectile_motion(10,45,fps=120)
    assert result["range_m"]==pytest.approx(10.1937,rel=1e-3)
    assert max(row["height_m"] for row in result["samples"])>2.4

def test_energy_and_impulse():
    assert kinetic_energy(2,3)==9
    assert gravitational_potential_energy(2,5)==pytest.approx(98.1)
    assert impulse(2,-3,4)==14

@pytest.mark.parametrize("args",[(-1,0.5),(1,1.1),(1,float("nan"))])
def test_bounce_rejects_invalid_inputs(args):
    with pytest.raises(ValueError): bounce_series(args[0],args[1])

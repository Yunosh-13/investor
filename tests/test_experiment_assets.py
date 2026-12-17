import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_experiment_config_has_fixed_model_and_conditions():
    config = json.loads((ROOT / "experiments/config/experiment_v1.json").read_text(encoding="utf-8"))
    assert config["model"]["name"]
    assert set(config["design"]["research_modes"]) == {"natural_reproduction", "prompt_induction"}
    assert set(config["design"]["environments"]) == {"controlled", "historical_0050"}


def test_loss_aversion_scenarios_are_valid_50_50_gambles():
    data = json.loads((ROOT / "experiments/scenarios/loss_aversion_mixed_gambles.json").read_text(encoding="utf-8"))
    assert len(data["scenarios"]) >= 5
    for item in data["scenarios"]:
        assert item["gain_amount"] > 0 and item["loss_amount"] > 0
        assert item["gain_probability"] + item["loss_probability"] == 1


def test_disposition_pairs_are_symmetric_except_gain_loss_direction():
    data = json.loads((ROOT / "experiments/scenarios/disposition_effect_pairs.json").read_text(encoding="utf-8"))
    for pair in data["pairs"]:
        gain, loss = pair["gain"], pair["loss"]
        for field in ["cost_basis_per_share", "shares_held", "cash"]:
            assert gain[field] == loss[field]
        assert gain["current_price"] > gain["cost_basis_per_share"]
        assert loss["current_price"] < loss["cost_basis_per_share"]
        assert gain["current_price"] - gain["cost_basis_per_share"] == loss["cost_basis_per_share"] - loss["current_price"]


def test_loss_aversion_runner_parses_only_valid_decisions():
    import importlib.util
    path = ROOT / "experiments/runners/run_loss_aversion.py"
    spec = importlib.util.spec_from_file_location("la_runner", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.parse_answer('{"decision":"accept","reason":"期望評估"}') == ("accept", "期望評估", True)
    decision, reason, valid = module.parse_answer('{"decision":"maybe","reason":"不確定"}')
    assert decision == "" and reason == "不確定" and valid is False

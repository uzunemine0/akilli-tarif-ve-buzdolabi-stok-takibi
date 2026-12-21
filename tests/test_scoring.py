import pytest
from src.services.scoring_service import calculate_s_score, rank_recipes


# 1. Test: Tüm değerler en yüksek (1.0) olduğunda S skoru tam 1.0 çıkmalı
def test_s_score_maximum():
    assert calculate_s_score(1.0, 1.0, 1.0, 1.0) == 1.0


# 2. Test: Tüm değerler 0.0 olduğunda S skoru 0.0 çıkmalı
def test_s_score_minimum():
    assert calculate_s_score(0.0, 0.0, 0.0, 0.0) == 0.0


# 3. Test: Ağırlıkların doğru hesaplanması (%40 I + %25 M + %20 T + %15 H)
def test_s_score_weighted_calculation():
    assert calculate_s_score(0.8, 0.6, 1.0, 0.4) == 0.73


# 4. Test: İsraf kurtarma (%40) yüksek olan tarif, hazırlama süresi (%15) yüksek olanın önüne geçmeli
def test_waste_recovery_has_highest_priority():
    recipes = [
        {"name": "Hızlı Ama İsraf Kurtarmayan Tarif", "I": 0.1, "M": 0.5, "T": 0.5, "H": 1.0},
        {"name": "İsraf Kurtaran Tarif", "I": 1.0, "M": 0.5, "T": 0.5, "H": 0.1},
    ]
    ranked = rank_recipes(recipes)
    assert ranked[0]["name"] == "İsraf Kurtaran Tarif"


# 5. Test: 0 ile 1 dışındaki hatalı puanlarda sistem uyarı (ValueError) vermeli
def test_invalid_score_raises_error():
    with pytest.raises(ValueError):
        calculate_s_score(1.5, 0.5, 0.5, 0.5)
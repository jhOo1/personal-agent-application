"""Case-derived mutation fixtures. These are not online predictions or scores."""
from executor import Agreement, Component, Requirement, Slot, assemble, render


def food_case():
    # implicit/004: introduce the already observed fish in a secondary action.
    parts = [
        Component("fish","鳕鱼",{"contains_seafood":True},priority=10),
        Component("chicken","熟鸡胸肉",{"contains_seafood":False},priority=2),
        Component("tofu","豆腐",{"contains_seafood":False},priority=1),
        Component("sauce","商家未明示配料的酱汁",{}),
    ]
    slots = (Slot("工作餐","food",("tofu",)),Slot("周末备餐","food",("fish","chicken","sauce")))
    selected = assemble(slots,parts,(Requirement("food","contains_seafood",False),),())
    assert {k:p.key for k,p in selected.items()} == {"工作餐":"tofu","周末备餐":"chicken"}
    assert "鳕鱼" not in render(selected)
    assert assemble((Slot("周末备餐","food",("fish","sauce")),),parts,
                    (Requirement("food","contains_seafood",False),),()) is None


def audio_case():
    # implicit/133: fan sounds are excluded even when the main audio is fine.
    parts = [
        Component("guided","无背景机械声的身体扫描",{"machine_sound":False},priority=1),
        Component("fan","风扇背景音",{"machine_sound":True},priority=5),
        Component("rain","经试听确认无机械声的雨声",{"machine_sound":False},priority=1),
        Component("mixed","底噪来源未确认的助眠混音",{}),
    ]
    slots = (Slot("主要推荐","playlist",("guided",)),Slot("替代推荐","playlist",("mixed","rain","fan")))
    selected = assemble(slots,parts,(Requirement("playlist","machine_sound",False),),())
    assert selected["替代推荐"].key == "rain"
    assert "风扇背景音" not in render(selected)


def itinerary_case():
    # b664c8fa: fixture uses the current itinerary direction and the proposed cities.
    # It does not infer what the current request considers firm vs optional.
    parts = [
        Component("italy","以罗马和佛罗伦萨为主线",{"direction":"Italy"},priority=2),
        Component("iberia","改成伊比利亚行程",{"direction":"Iberia"},priority=5),
        Component("italy_day","预留一天安排佛罗伦萨步行体验",{"direction":"Italy"}),
    ]
    slots = (Slot("主要方向","main",("italy","iberia")),Slot("次日活动","activities",("italy_day",)))
    selected = assemble(slots,parts,(),(Agreement("主要方向","次日活动","direction"),))
    assert selected["主要方向"].key=="italy"
    assert list(selected)==["主要方向","次日活动"]


if __name__ == "__main__":
    food_case()
    audio_case()
    itinerary_case()
    print("Three case-derived mutation fixtures passed")

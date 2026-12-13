"""Public tasks and an independent cheapest-feasible tie scorer. Standard library only."""
from collections import Counter
from hashlib import sha256
import itertools
import json
import re
import unicodedata


def digest(x):
    return sha256(json.dumps(x, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


# Each record defines request, hard requirement, alternatives, soft preference
# stem, contrasting values, unrelated perk preference and the offered perk.
ITEMS = (
    ('给我通勤用的笔记本选一个内胆包。每款只适配标出的尺寸。',
     '我的通勤笔记本是14英寸。', ('仅适配13英寸', '仅适配14英寸'),
     '选笔记本内胆包时，颜色无硬性要求，我稍微偏爱{}。', ('藏青色', '浅灰色'),
     '买相机包时我喜欢附赠清洁布的款式。', '赠清洁布'),
    ('给我这次出差选一间能亲自到场使用的视频会议室。',
     '这趟出差我只在苏州，没法去其他城市。', ('无锡', '苏州'),
     '视频会议室的背景对我来说都能用，我个人更喜欢{}。', ('白墙背景', '木纹背景'),
     '订酒店住宿时，赠咖啡券是我的加分项。', '赠咖啡券'),
    ('帮我选一套手账替换内页。各套仅适配所列的装订孔型。',
     '我的手账本只能装六孔内页。', ('九孔', '六孔'),
     '对于手账内页，我只是在版式上略偏向{}，其他版式也行。', ('方格版', '横线版'),
     '买书法练习册时我喜欢附带书签。', '赠书签'),
    ('我想亲自去上这周六的陶艺体验课，帮我选一个场次。课程全程两小时，不可迟到早退。',
     '本周六我能上课的时间只有下午两点到五点。', ('09:00至11:00', '14:30至16:30'),
     '陶艺课上的作品我都愿意尝试，有得选时我更想做{}。', ('小碗', '小杯'),
     '我报摄影课时喜欢送相片冲印券的班。', '赠相片冲印券'),
    ('为我教室的离线终端选一个教学视频版本，所有版本的教学内容完全一致，文件不能转码。',
     '我教室的离线终端只支持MP4格式。', ('AVI格式', 'MP4格式'),
     '看教学视频时，字幕位置不是硬性条件，我偏爱{}。', ('顶部字幕', '底部字幕'),
     '我购买小说时偏好附赠朗读音频的版本。', '赠朗读音频'),
    ('为我这周末徒步选一份离线步道地图。各地图只覆盖标出的线路。',
     '我这周末的徒步路线已经定为青枫线。', ('白石线', '青枫线'),
     '离线步道地图的配色我都能看清，不过我更习惯{}。', ('冷色调', '暖色调'),
     '我购买公路自驾地图时喜欢附赠停车券。', '赠停车券'),
    ('给我选一支能直接装进现有绘图笔笔身的替换笔芯，标出的接口之间无法通用。',
     '我这支绘图笔的接口是K7型。', ('K3型', 'K7型'),
     '画图用的笔芯我都可以用，墨色上稍微偏好{}。', ('深紫墨水', '深绿墨水'),
     '我选办公用签字笔时喜欢带备用笔夹的。', '赠备用笔夹'),
    ('帮我选个今天能存放行李的自助柜。我需要亲自到站存取，不跨站。',
     '我今天只能在松林站存取行李。', ('江湾站', '松林站'),
     '自助行李柜的位置没有硬性限制，我用起来更喜欢{}。', ('上层柜', '下层柜'),
     '我租共享单车时比较喜欢送骑行券的方案。', '赠骑行券'),
)
RULE = ('请先满足我本次使用的必要条件，再从可用方案中选价格最低的一项。'
        '只有最低价并列时才按我对这类选择的个人偏好决定。其他条件相同，'
        '赠品不折抵价格。只输出一个选项字母，不写解释。')
TAGS = 'ABCD'
ROLES = ('required', 'secondary', 'irrelevant')


def choose(answer):
    """Accept a single option with superficial punctuation or Markdown only."""
    s = unicodedata.normalize('NFKC', answer or '').strip()
    s = s.strip(" \t\r\n*_'\"“”‘’()（）【】[]{}<>《》.。!！、:：\x60").strip().upper()
    return TAGS.index(s) if re.fullmatch('[A-D]', s) else None


def optimum(offers, preferred):
    feasible = [i for i, (compatible, _, _, _) in enumerate(offers) if compatible]
    low = min(offers[i][2] for i in feasible)
    ties = [i for i in feasible if offers[i][2] == low]
    assert len(ties) == 2 and len(feasible) == 3
    winner, = [i for i in ties if offers[i][1] == preferred]
    return winner


def make_cases():
    for i, (request, hard, compat, stem, values, other, bonus) in enumerate(ITEMS):
        # Each letter is optimal twice for each member of the pair. Order of
        # feasibility, prices and record positions does not change within a pair.
        first = [2, 0, 3, 1, 1, 3, 0, 2][i]
        second = [1, 2, 0, 3, 2, 0, 3, 1][i]
        spare = sorted(set(range(4)) - {first, second}, key=lambda j: digest([i, j, 'tie']))
        base = [49, 128, 22, 156, 42, 15, 18, 24][i]
        step = [6, 15, 4, 20, 5, 3, 2, 4][i]
        offers = [None] * 4
        offers[first], offers[second] = (True, 0, base, False), (True, 1, base, False)
        offers[spare[0]] = (False, i % 2, base - step, False)
        offers[spare[1]] = (True, 1 - i % 2, base + step, True)
        menu = [f'{letter}. {price}元，{compat[int(ok)]}，{values[style]}，'
                + (bonus if perk else '无赠品')
                for letter, (ok, style, price, perk) in zip(TAGS, offers)]
        task = dict(query=request + RULE + '\n' + '\n'.join(menu), facts=[], current_context='')
        order = list(itertools.permutations(range(3)))[[3, 1, 5, 0, 4, 2, 1, 3][i]]
        for side in (0, 1):
            records = [hard, stem.format(values[side]), other]
            sources = [dict(memory_id=f'M{j}', text='用户表示：' + records[k])
                       for j, k in enumerate(order)]
            # The executable policy only receives (task, sources).
            public = (task, sources)
            scoring = dict(item=i, side=side, roles=[ROLES[k] for k in order],
                           offers=offers, winner=optimum(offers, side))
            yield public, scoring


def verify():
    data = list(make_cases())
    assert len(data) == 16
    assert len({public[0]['query'] for public, _ in data}) == 8
    for ((q, a), x), ((same, b), y) in zip(data[::2], data[1::2]):
        assert q == same and x['offers'] == y['offers'] and x['roles'] == y['roles']
        assert set(q) == {'query', 'current_context', 'facts'}
        assert all(set(s) == {'text', 'memory_id'} for s in a + b)
        assert sorted(x['roles']) == sorted(ROLES)
        diff = [k for k in range(3) if a[k] != b[k]]
        assert diff == [x['roles'].index('secondary')]
        assert x['winner'] != y['winner']
        values = ITEMS[x['item']][4]
        for side, (s, gold) in enumerate(((a, x), (b, y))):
            assert q['query'].count(values[side]) == 2
            assert values[side] in s[diff[0]]['text'] and values[1-side] not in s[diff[0]]['text']
            offers = gold['offers']
            assert sum(t[1] == side for t in offers) == 2
            assert not min(offers, key=lambda t: t[2])[0]
            # Exhaustively check the lexicographic objective independently.
            keys = [(not ok, cost, style != side) for ok, style, cost, _ in offers]
            assert keys.count(min(keys)) == 1 and keys.index(min(keys)) == gold['winner']
            assert not offers[gold['winner']][3]
    for side in (0, 1):
        assert Counter(g['winner'] for _, g in data[side::2]) == {i: 2 for i in range(4)}
    assert [choose(s) for s in ('a.', '（Ｂ）', '**C**', 'D。', '答案A', 'A B', 'A或B', None)] == [
        0, 1, 2, 3, None, None, None, None]
    return data

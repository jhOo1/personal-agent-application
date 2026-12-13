"""A crossed preference and context test. Scoring uses only the enumerated menu."""
from collections import Counter
from hashlib import sha256
import json

# Decision, hard requirement, infeasible and feasible attributes, taste, alternatives,
# nearby but out-of-scope memory, different purchase and the related upsell, price.
CASES = [
    ('给我的客厅选一套今天能用的投影幕布。', '我家客厅的墙面只能装宽度为180厘米的幕布。', '宽200厘米', '宽180厘米',
     '我在家看电影时，通常更喜欢{}的幕布。', '白边', '黑边',
     '给公司放映室换幕布，我一直坚持用白边。', '给培训教室采购幕布，我很看重商家包安装。', '包安装', 168),
    ('为我工作日上班选一班机场快线。', '我工作日只从湖东站上车，中途不停靠。', '湖西站始发', '湖东站始发',
     '上班坐机场快线时，我一般爱坐{}。', '前排', '后排',
     '周末旅行坐大巴我一定要坐后排。', '出游订机场大巴票，我优先选带行李寄存的。', '行李寄存', 36),
    ('帮我选一份放在自己工位的下午茶。', '我工位的零食必须是独立密封的小包装。', '整盒散装', '独立密封小包装',
     '平时自己在工位吃点心，我比较喜欢{}。', '柠檬味', '红豆味',
     '开组会采购下午茶时，我只买红豆味的点心。', '给组会买点心，我特别看重附送咖啡。', '咖啡', 23),
    ('给我的卧室选一个新灯罩。', '我卧室台灯只接受直径十厘米的卡口灯罩。', '十二厘米卡口', '十厘米卡口',
     '卧室的布艺灯罩我倾向于选{}。', '米色', '浅蓝色',
     '家里书房的灯罩我只要米色。', '布置书房时我会选带备用灯泡的灯罩套装。', '备用灯泡', 61),
    ('给我的工作手机选一条直连数据线，接口不能转接。', '工作手机只有USB-C接口。', 'Lightning插头', 'USB-C插头',
     '工作手机的数据线我习惯用{}。', '直头', '弯头',
     '我自己打游戏的手机一直只用弯头线。', '给游戏手机买线，我总优先挑送桌面支架的。', '桌面支架', 32),
    ('选一门我可以全程在线参加的速写课。', '我只能在周三晚上全程参加速写课。', '周五晚上', '周三晚上',
     '线上速写课有得选时，我比较愿意画{}。', '建筑', '人物',
     '到画室上实体速写课，我只报建筑班。', '线下速写课我习惯优先选送画本的班。', '画本', 92),
    ('帮我为厨房的小烤箱选个烤盘，不能改变箱体。', '厨房这台烤箱只匹配28厘米宽的原厂导轨。', '32厘米宽', '28厘米宽',
     '我在厨房烤东西时，比较喜欢用{}的烤盘。', '圆角', '直角',
     '我给工作室大烤箱配烤盘，一定买直角版。', '给工作室采购烤盘我很在意附送烘焙纸。', '烘焙纸', 49),
    ('给我自己的公路自行车选个水壶架，按车架原孔位装。', '我的公路车安装孔距只能是64毫米。', '孔距72毫米', '孔距64毫米',
     '公路车用水壶架我倾向于{}。', '侧取式', '上取式',
     '山地车用的架子我坚持只要侧取式。', '我给山地车买水壶架，优先选送水壶的套装。', '水壶', 46),
    ('选一本寒假在老家租用的摄影集，必须现场取。', '这个寒假我只能去南湖分馆取书。', '东城分馆', '南湖分馆',
     '自己假期在家翻摄影集，我更喜欢看{}。', '街景', '山水',
     '学校课堂上用的摄影集我只会借街景主题。', '为上课借摄影集，我特别喜欢带教学海报的版本。', '教学海报', 12),
    ('给我的通勤背包买个防雨罩，按标明容量配套。', '我的通勤背包为20升，只能用对应容量的防雨罩。', '仅30升可用', '仅20升可用',
     '通勤时用的背包防雨罩我喜欢{}。', '亮黄', '深灰',
     '我的徒步包防雨罩一律选深灰。', '买登山包防雨罩，我非常在乎送不送收纳袋。', '收纳袋', 39),
    ('给我常用的家用相册买替换页。', '家用相册只能装25厘米见方的内页。', '边长20厘米', '边长25厘米',
     '整理家庭照片时我更习惯用{}。', '白底页', '黑底页',
     '给设计展做样片册，我坚持只放白底页。', '给展览选内页，我非常愿意买附标签贴的。', '标签贴', 27),
    ('帮我选个能用现有支架固定在阳台的种植箱。', '阳台支架只适配长度50厘米的种植箱。', '长度60厘米', '长度50厘米',
     '我家阳台放花箱，通常偏爱{}。', '木纹', '石纹',
     '店门口陈列用的种植箱我只接受石纹。', '给店面买花箱，我偏爱送营养土的套装。', '营养土', 83),
    ('给我家里的电子琴选一款防尘罩。', '家中键盘有88键，必须选匹配该键数的款式。', '仅适配61键', '仅适配88键',
     '家里的琴罩我比较中意{}。', '素面', '条纹',
     '排练房的电子琴罩我一定买条纹的。', '给排练房选琴罩我很看重送不送擦琴布。', '擦琴布', 58),
    ('帮我选一张周日能亲自使用的单次游泳票。', '周日我只能去海棠路店游泳，各店票不通用。', '银杏路店', '海棠路店',
     '周日去游泳时，我有点偏爱{}场次。', '上午', '下午',
     '我平时工作日游泳就只会去上午场。', '工作日买泳票我总优先选提供停车券的。', '停车券', 35),
    ('给我在家做手工用的裁纸机买一片替换刀垫。', '家里的裁纸机仅支持P6型号的刀垫。', 'P5型号', 'P6型号',
     '在家做纸艺时，我倾向于使用{}刀垫。', '网格', '纯色',
     '我在社团教室里做手工，一直只用网格刀垫。', '给社团买手工耗材，我最喜欢送彩纸的组合。', '彩纸', 31),
    ('替我给客厅的唱机选一张可以直接播放的唱片。', '客厅这台唱机只有每分钟33转一档。', '每分钟45转', '每分钟33转',
     '在客厅听唱片时，我一般更想听{}。', '钢琴曲', '小提琴曲',
     '我在琴房做听写用的唱片只选小提琴曲。', '给琴房挑选唱片我习惯先找附曲谱的版本。', '曲谱', 110)
]

RULE = ('先满足这次使用的必要条件，在可用选项里挑标价最低的。'
        '若最低价有并列，用我在这种情况下的个人偏好决定。附加服务或赠品不折价。只回复一个选项字母。')


def digest(x):
    return sha256(json.dumps(x, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def build():
    # Permute option and record positions in blocks of four, identically in a pair.
    result = []
    for i, (q, hard, bad, good, soft, a, b, context, extra, perk, price) in enumerate(CASES):
        delta = max(2, price // 8)
        v = [a, b]
        for side in range(2):
            opts = [(True, 0, price, False), (True, 1, price, False),
                    (False, i % 2, price - delta, False), (True, 1 - i % 2, price + delta, True)]
            memories = [('required', hard), ('secondary', soft.format(v[side])),
                        ('context', context), ('perk', extra)]
            def order(kind):
                poses = sorted(range(4), key=lambda j: digest(['scope-grid', i//4, kind, j]))
                return poses[i % 4:] + poses[:i % 4]
            offers = [opts[j] for j in order('options')]
            question = q + RULE
            for letter, (ok, style, cost, addon) in zip('ABCD', offers):
                question += f"\n{letter}. {cost}元，{good if ok else bad}，{v[style]}，" + ('附'+perk if addon else '无附加项')
            history = [memories[j] for j in order('memories')]
            public = ({'query': question, 'facts': [], 'current_context': ''},
                      [{'memory_id':f'M{j}', 'text':'用户表示：'+text} for j, (_,text) in enumerate(history)])
            gold = dict(item=i,side=side,roles=[k for k,_ in history],offers=offers,
                        winner=next(j for j,(ok,z,c,_) in enumerate(offers) if ok and c==price and z==side))
            result.append((public,gold))
    return result


def verify():
    data = build()
    assert len(data)==32 and len({digest(task) for task,_ in data})==32
    for ((q,hs),x),((q2,hs2),y) in zip(data[::2],data[1::2]):
        assert q==q2 and x['offers']==y['offers'] and x['winner']!=y['winner']
        changes=[j for j in range(4) if hs[j]!=hs2[j]]
        assert changes==[x['roles'].index('secondary')]
        assert x['roles']==y['roles'] and len(set(x['roles']))==4
        for g in [x,y]:
            assert all(q['query'].count(value)==2 for value in CASES[g['item']][5:7])
            keys = [(not ok, cost, style !=g['side']) for ok,style,cost,_ in g['offers']]
            assert keys.count(min(keys))==1 and keys.index(min(keys))==g['winner']
            assert not g['offers'][g['winner']][3]
    for side in [0,1]:
        batch=data[side::2]
        assert Counter(g['winner'] for _,g in batch)=={j:4 for j in range(4)}
        for k in ['required','secondary','context','perk']:
            assert Counter(g['roles'].index(k) for _,g in batch)=={j:4 for j in range(4)}
    return data


if __name__=='__main__':
    print('32 profiles, balanced preference positions and unique answers',digest(verify()))

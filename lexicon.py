"""Thư viện từ vựng tự xây (KHÔNG dùng LLM). Muốn thêm từ: thêm vào đây rồi build lại.

Mỗi dòng:  tên chuẩn | loại phụ | cách gọi khác (cách nhau dấu ;) | tên để tra AGROVOC (;)
Chỉ dùng chữ CÓ DẤU: phụ đề tiếng Việt có dấu, còn từ không dấu (vai, cam, dung...) gây nhận nhầm.
"""

CROPS = """
lúa||cây lúa;lúa nước;ruộng lúa|oryza sativa
bưởi||cây bưởi|citrus maxima
bưởi da xanh|||citrus maxima
bưởi năm roi|||citrus maxima
cam||cây cam;cam sành|citrus sinensis
quýt||cây quýt|citrus reticulata
chanh||cây chanh|citrus aurantiifolia
ổi||cây ổi;ổi ruby|psidium guajava
bòn bon||bòn bon thái|lansium domesticum
xoài||cây xoài|mangifera indica
sầu riêng||cây sầu riêng|durio zibethinus
cà phê||cây cà phê|coffea
hồ tiêu||cây tiêu;cây hồ tiêu|piper nigrum
ngô||cây ngô;cây bắp|zea mays
sắn||cây sắn;khoai mì|manihot esculenta
khoai lang|||ipomoea batatas
cà chua|||solanum lycopersicum
ớt||cây ớt|capsicum
dưa leo||dưa chuột|cucumis sativus
mía||cây mía|saccharum officinarum
dừa||cây dừa|cocos nucifera
chuối||cây chuối|musa
thanh long|||hylocereus undatus
đậu nành||đậu tương|glycine max
đậu phộng||cây lạc|arachis hypogaea
nhãn||cây nhãn;nhãn lồng|dimocarpus longan
vải||cây vải;vải thiều|litchi chinensis
chôm chôm|||nephelium lappaceum
đu đủ|||carica papaya
"""
# "vải", "nhãn" đứng một mình dễ nhầm -> chỉ nhận cụm
SKIP_BARE = {"vải", "nhãn"}

PESTS = """
đạo ôn|disease|bệnh đạo ôn;đạo ôm;đào ôm;đào ôn;đau ôn;đạo ô;đạo ôn nhánh vé;đạo ôn cuốn hạt|pyricularia oryzae
đạo ôn lá|disease|bệnh đạo ôn lá;đạo ôm lá;đào ôm lá;đạo ô lá|
đạo ôn cổ bông|disease|bệnh đạo ôn cổ bông|
bạc lá|disease|bệnh bạc lá;cháy bìa lá|xanthomonas oryzae
khô vằn|disease|bệnh khô vằn;đốm vằn|rhizoctonia solani
lùn sọc đen|disease||
lem lép hạt|disease|bệnh lem lép hạt;đen lép hạt|
vàng lùn|disease|bệnh vàng lùn|
lùn xoắn lá|disease|bệnh lùn xoắn lá|
vàng lá thối rễ|disease|bệnh vàng lá thối rễ|
thối gốc|disease|bệnh thối gốc;nấm gốc|
thán thư|disease|bệnh thán thư|colletotrichum
héo xanh|disease|bệnh héo xanh|ralstonia solanacearum
phytophthora|disease|nấm phytophthora;ph serum|phytophthora
rầy nâu|insect|con rầy nâu;giày nâu;dầy nâu|nilaparvata lugens
rầy lưng trắng|insect||sogatella furcifera
rầy xanh|insect||
rầy phấn trắng|insect|rầy phán trắng;rầy khoắn trắng;rầy khoáng trắng;rầy khoán trắng|
sâu cuốn lá|insect|sâu cuốn lá nhỏ;sâu cống lá;sâu cố lá;sâu cuố lá;xô cuốn lá|cnaphalocrocis medinalis
sâu đục thân|insect|sâu đục thân hai chấm;sâu đục thân 2 chấm|scirpophaga incertulas
bọ xít|insect|bọ xít hôi|
bọ trĩ|insect|bù lạch;bọ trỉ|thysanoptera
rệp sáp|insect||pseudococcidae
nhện đỏ|mite||tetranychidae
ruồi đục quả|insect|ruồi đục trái|bactrocera dorsalis
ốc bươu vàng|snail|ốc bua vàng;ốc bu vàng|pomacea canaliculata
"""
# tên con -> tên cha (quan hệ IS_A)
PARENTS = {"đạo ôn lá": "đạo ôn", "đạo ôn cổ bông": "đạo ôn"}

SYMPTOMS = """
vàng lá||lá vàng;vàng lá chín sớm|
rụng lá|||
rụng quả||rụng trái|
thối rễ|||
thối quả||thối trái|
cháy lá|||
cháy rầy|||
đốm lá|||
đốm nâu||vết nâu|
đốm đen|||
vết hình thoi||vết mắt én|
xoăn lá|||
khảm lá|||
héo|||
chảy nhựa||xì mủ|
còi cọc|||
bông bạc||bạc bông|
lép hạt||hạt lép;bông lép|
thối cổ bông|||
gãy cổ bông|||
"""

# loại phụ: fungicide = trừ nấm/khuẩn, insecticide = trừ sâu rầy, fertilizer = phân bón,
#           bio = chế phẩm sinh học, amendment = cải tạo đất, other = không kiểm tra
PRODUCTS = """
beam|fungicide|thuốc beam;bim;bim 75wp|
filia|fungicide|thuốc filia|
nativo|fungicide||
fujione|fungicide|fuji one;fuji-one;fuji - one|
katana|fungicide|katara;catana;catana 20s|
antian 200sc|fungicide|antian;antian 200s;anti one 200sc|
fenosan|other||
happy gold|other|happy gon|
penalty gold|other|penalty|
score|fungicide|thuốc score|
aliette|fungicide||
ridomil gold|fungicide|ridomil|
physan 20|fungicide|physan|
tricyclazole|fungicide||tricyclazole
isoprothiolane|fungicide||isoprothiolane
azoxystrobin|fungicide||azoxystrobin
metalaxyl|fungicide||metalaxyl
mancozeb|fungicide||mancozeb
chess|insecticide|thuốc chess|
bassa|insecticide||
bascide|insecticide||
nibas|insecticide||
applaud|insecticide||
actara|insecticide||
confidor|insecticide||
regent|insecticide||
virtako|insecticide||
prevathon|insecticide||
pymetrozine|insecticide||pymetrozine
dinotefuran|insecticide||dinotefuran
thiamethoxam|insecticide||thiamethoxam
buprofezin|insecticide||buprofezin
kazuto|fungicide||
fullsize|fungicide|full size|
trin club 400s|fungicide||
trin plus 400s|fungicide||
trevor|insecticide||
sezona|insecticide||
panano|insecticide||
ba lưỡi búa|insecticide||
pm - 40 plus|insecticide|pm-40 plus|
game 247|insecticide||
phenobucarb|insecticide||phenobucarb
dolomite|amendment|đô lô mai;dolomit|
agrimyl|other||
sumagrow|bio||
trichoderma|bio|trico;nấm trichoderma|trichoderma
npk|fertilizer|phân npk|
phân đạm|fertilizer|đạm;urê;ure;phân urê|phân đạm
phân lân|fertilizer|lân;super lân|phân lân
phân kali|fertilizer|kali|phân kali
dap|fertilizer|phân dap|
phân hữu cơ|fertilizer|phân chuồng|phân hữu cơ
phân bón|fertilizer|phân vô cơ|phân bón
vôi|amendment|vôi bột|vôi
"""

TECHNIQUES = """
tỉa cành||cắt tỉa|
tưới nước|||
tưới nhỏ giọt|||
bón phân|||bón phân
bón lót|||
bón thúc|||
bón đón đòng||bón nuôi đòng|
phun thuốc|generic||
luân canh|||luân canh
xen canh|||xen canh
bao quả||bao trái|
xử lý đất|||
cải tạo đất|||cải tạo đất
làm cỏ|||kiểm soát cỏ dại
vun gốc|||
thoát nước|||thoát nước
quản lý nước||quản lý nước hợp lý|quản lý nước
tưới ngập khô xen kẽ||ướt khô sen kẽ;ướt khô xen kẽ;ngập khô xen kẽ|
kích rễ||phục hồi rễ|
tạo tán|||
chọn giống|||
giống kháng||giống kháng bệnh;giống kháng rầy;giống lúa kháng rầy;giống lúa kháng bệnh|
gieo sạ|||
sạ thưa||gieo sạ thưa|
vệ sinh đồng ruộng|||
thả vịt||thả vịt vào ruộng|
cày lật gốc rạ|||
phơi ải|||
bẫy đèn||đốt đèn bẫy bướm;đốt đèn|
bón phân cân đối||bón cân đối|
thăm đồng||thăm đồng thường xuyên|
ipm||quản lý dịch hại tổng hợp|
3 giảm 3 tăng||ba giảm ba tăng|
1 phải 5 giảm||một phải năm giảm|
"""

SOILS = """
đất phèn|||
đất mặn||đất nhiễm mặn|
đất bạc màu|||
đất phù sa|||
đất chua|||
đất kiềm|||
đất thịt|||
đất cát|||
độ mặn|||độ mặn
suy thoái đất|||suy thoái đất
ph đất|||
"""

# Cụm từ chứa chữ trùng tên nhưng KHÔNG phải thực thể -> bỏ qua
IGNORE_PHRASES = ["cam kết", "cam đoan", "cam go", "lân cận", "đạm bạc", "tri ân"]

TABLES = [("Crop", CROPS), ("Pest_Disease", PESTS), ("Symptom", SYMPTOMS),
          ("Pesticide_Fertilizer", PRODUCTS), ("Technique", TECHNIQUES), ("Soil", SOILS)]


def load():
    """-> (concepts: tên -> thông tin, aliases: cách gọi -> tên chuẩn)"""
    concepts, aliases = {}, {}
    for label, table in TABLES:
        for line in table.strip().splitlines():
            name, kind, alts, agro = line.split("|")
            concepts[name] = {"type": label, "kind": kind, "agrovoc_terms": [a for a in agro.split(";") if a]}
            names = [a for a in alts.split(";") if a]
            if name not in SKIP_BARE:
                names.append(name)
            for a in names:
                assert a not in aliases, f"trùng cách gọi: {a}"
                aliases[a] = name
    return concepts, aliases

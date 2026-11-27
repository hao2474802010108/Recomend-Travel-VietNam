"""Tạo lại bộ dữ liệu MÔ PHỎNG; không phải dữ liệu Traveloka/Booking.

Chạy: python tools/generate_demo.py. File SQLite đang tồn tại không tự bị ghi đè.
Muốn dùng bộ dữ liệu mới: sao lưu rồi xóa instance/vivu.db trước khi chạy lại app.
"""
import csv  # Ghi các điểm được chọn trong từng chuyến.
import json  # Xuất danh mục điểm đến cho ứng dụng.
import random  # Chọn tuyến theo trọng số và tạo biến thể.
from pathlib import Path

# Lấy thư mục gốc từ vị trí tệp, để lệnh chạy được từ thư mục khác.
ROOT = Path(__file__).resolve().parents[1]

# id, slug, tên, nét đặc trưng, miền, nhóm, chi phí min/max mỗi ngày, số ngày,
# mô tả, ba trải nghiệm. Chi phí là số liệu minh họa để thử bộ lọc.
CATALOG = [
    (1,"hoi-an","Hội An","Những con phố màu thời gian","trung","di-san",450000,900000,2,
     "Một nhịp sống chậm bên những nếp nhà vàng và dòng sông Hoài. Dành thời gian đi bộ qua các con phố nhỏ, ghé một quán cà phê và thưởng thức hương vị địa phương.",
     ["Dạo phố cổ","Ngắm đèn lồng","Khám phá ẩm thực"]),
    (2,"da-nang","Đà Nẵng","Thành phố bên biển xanh","trung","bien",550000,1100000,3,
     "Biển, núi và nhịp sống đô thị gặp nhau trong một điểm đến. Một ngày có thể bắt đầu bằng bãi biển, tiếp nối bằng quán ăn nhỏ và khép lại bên sông Hàn.",
     ["Dạo biển Mỹ Khê","Khám phá Sơn Trà","Đi bộ bên sông Hàn"]),
    (3,"hue","Huế","Một miền di sản, một miền thơ","trung","di-san",400000,850000,2,
     "Những công trình xưa, các khu vườn yên tĩnh và dòng Hương tạo nên chất riêng của Huế. Phù hợp với chuyến đi dành nhiều thời gian cho văn hóa và ẩm thực.",
     ["Tham quan Đại Nội","Dạo bên sông Hương","Thử món ăn Huế"]),
    (4,"quang-binh","Quảng Bình","Đi tìm vẻ đẹp của hang động","trung","sinh-thai",600000,1300000,3,
     "Một gợi ý cho người yêu cảnh quan núi đá vôi, sông và hang động. Có thể kết hợp hoạt động ngoài trời với khoảng nghỉ giữa thiên nhiên.",
     ["Khám phá Phong Nha","Trải nghiệm sông nước","Đi bộ giữa thiên nhiên"]),
    (5,"da-lat","Đà Lạt","Hẹn nhau giữa những đồi thông","trung","nui",500000,1000000,3,
     "Những con dốc, đồi thông và quán cà phê mang đến nhiều khoảng nghỉ cho chuyến đi. Đà Lạt hợp với người muốn thong thả khám phá cảnh quan cao nguyên.",
     ["Dạo hồ Xuân Hương","Ghé quán cà phê","Khám phá đồi thông"]),
    (6,"nha-trang","Nha Trang","Một kỳ nghỉ mang vị biển","trung","bien",600000,1400000,3,
     "Dành một vài ngày để đi dạo ven biển, tìm hiểu các công trình văn hóa và thưởng thức ẩm thực địa phương. Các hoạt động trên biển tùy điều kiện thực tế.",
     ["Đi bộ ven biển","Tham quan tháp Bà","Thưởng thức ẩm thực biển"]),
    (7,"phu-quoc","Phú Quốc","Chậm lại giữa đảo xanh","nam","bien",800000,1800000,4,
     "Một lựa chọn cho kỳ nghỉ trên đảo với thời gian bên bờ biển và các làng chài. Hãy dành những buổi chiều thong thả để ngắm cảnh và tìm món ăn yêu thích.",
     ["Ngắm cảnh bờ biển","Ghé làng chài","Khám phá ẩm thực đảo"]),
    (8,"ha-noi","Hà Nội","Gặp một Hà Nội rất riêng","bac","do-thi",550000,1200000,3,
     "Những con phố nhiều lớp ký ức, hồ nước và quán ăn nhỏ là điểm bắt đầu cho chuyến khám phá thủ đô. Đi bộ giúp cảm nhận rõ hơn nhịp sống nơi đây.",
     ["Dạo khu phố cổ","Đi bộ hồ Hoàn Kiếm","Ghé không gian văn hóa"]),
    (9,"ha-long","Hạ Long","Giữa muôn trùng núi và nước","bac","bien",800000,1800000,2,
     "Cảnh quan núi đá vôi và mặt vịnh mở ra một hành trình ngắm cảnh khác biệt. Có thể dành thời gian khám phá bờ vịnh hoặc lựa chọn tour phù hợp điều kiện thực tế.",
     ["Ngắm cảnh vịnh","Dạo đường ven biển","Khám phá ẩm thực địa phương"]),
    (10,"ninh-binh","Ninh Bình","Bức tranh xanh bên núi đá","bac","sinh-thai",450000,950000,2,
     "Những dòng nước len giữa núi đá và ruộng đồng tạo nên một nhịp điệu nhẹ nhàng. Thích hợp để kết hợp ngắm cảnh, đạp xe và tìm hiểu di tích.",
     ["Khám phá Tràng An","Dạo vùng Tam Cốc","Tìm hiểu di tích Hoa Lư"]),
    (11,"sa-pa","Sa Pa","Một khoảng trời vùng cao","bac","nui",550000,1200000,3,
     "Những sườn núi, thung lũng và bản làng gợi mở nhiều cách khám phá. Có thể lựa chọn các tuyến đi bộ phù hợp thể lực và tôn trọng sinh hoạt của người dân.",
     ["Ngắm cảnh thung lũng","Tìm hiểu văn hóa bản làng","Đi bộ khám phá"]),
    (12,"ha-giang","Hà Giang","Những cung đường đầy cảm hứng","bac","nui",500000,1100000,4,
     "Cảnh quan cao nguyên đá và những con đường qua núi tạo nên dấu ấn của Hà Giang. Chuyến đi cần dành đủ thời gian di chuyển và lựa chọn phương tiện phù hợp.",
     ["Ngắm cao nguyên đá","Ghé các bản làng","Khám phá ẩm thực vùng cao"]),
    (13,"cao-bang","Cao Bằng","Một miền xanh để khám phá","bac","sinh-thai",450000,1000000,3,
     "Núi non và những dòng nước là điểm nhấn cho hành trình gần thiên nhiên. Có thể kết hợp các điểm ngắm cảnh và những khoảng nghỉ yên tĩnh.",
     ["Ngắm thác Bản Giốc","Khám phá cảnh quan núi","Tìm hiểu văn hóa địa phương"]),
    (14,"moc-chau","Mộc Châu","Hít một hơi đầy sắc xanh","bac","nui",400000,850000,2,
     "Không gian cao nguyên, những nông trại và các đồi xanh tạo cảm giác thư thả. Một gợi ý cho chuyến nghỉ ngắn với nhiều thời gian ngoài trời.",
     ["Ngắm đồi chè","Khám phá nông trại","Thưởng thức món địa phương"]),
    (15,"mai-chau","Mai Châu","Về thung lũng, về bình yên","bac","nui",400000,850000,2,
     "Thung lũng và những bản làng là nền cho chuyến đi chậm. Dành thời gian đi bộ, đạp xe và tìm hiểu đời sống địa phương theo cách tôn trọng cộng đồng.",
     ["Dạo các bản làng","Đạp xe ngắm cảnh","Tìm hiểu văn hóa địa phương"]),
    (16,"cat-ba","Cát Bà","Thêm một ngày giữa biển và rừng","bac","bien",600000,1300000,3,
     "Đảo, rừng và những vùng nước yên tạo điều kiện kết hợp nghỉ ngơi với khám phá. Các hoạt động ngoài trời cần lựa chọn theo thời tiết và sức khỏe.",
     ["Khám phá cảnh quan đảo","Đi bộ giữa thiên nhiên","Ngắm vùng vịnh"]),
    (17,"quy-nhon","Quy Nhơn","Đón gió ở một miền biển","trung","bien",500000,1000000,3,
     "Những cung đường ven biển và các quán ăn địa phương là gợi ý cho một kỳ nghỉ thong thả. Có thể kết hợp tham quan cảnh quan và tìm hiểu di tích.",
     ["Dạo đường ven biển","Ngắm cảnh Eo Gió","Thử món ăn địa phương"]),
    (18,"phu-yen","Phú Yên","Đi qua những miền biển đẹp","trung","bien",450000,950000,3,
     "Một hành trình dành cho người thích ngắm cảnh ven biển và những khoảng không thoáng đãng. Dành thời gian khám phá từng điểm thay vì đi quá vội.",
     ["Ngắm Gành Đá Đĩa","Dạo các bãi biển","Khám phá ẩm thực địa phương"]),
    (19,"phan-thiet","Phan Thiết","Nắng, cát và những ngày thảnh thơi","trung","bien",500000,1100000,2,
     "Cảnh quan cát và biển tạo nên nhiều góc trải nghiệm khác nhau. Kết hợp một buổi ngắm cảnh với thời gian nghỉ ngơi và món ăn địa phương.",
     ["Ngắm cảnh đồi cát","Dạo bờ biển","Khám phá làng chài"]),
    (20,"vung-tau","Vũng Tàu","Một cuộc hẹn ngắn với biển","nam","bien",500000,1100000,2,
     "Một gợi ý cho kỳ nghỉ ven biển ngắn ngày. Có thể đi dạo, ngắm cảnh từ các điểm cao và dành thời gian cho những quán ăn yêu thích.",
     ["Dạo đường ven biển","Ngắm cảnh thành phố","Thưởng thức ẩm thực biển"]),
    (21,"tp-ho-chi-minh","TP. Hồ Chí Minh","Thành phố của những cuộc gặp","nam","do-thi",550000,1300000,3,
     "Các công trình văn hóa, quán cà phê và nhịp sống đô thị mở ra nhiều trải nghiệm. Từ những khu phố quen đến các không gian sáng tạo, mỗi góc đều có câu chuyện riêng.",
     ["Tham quan bảo tàng","Khám phá quán cà phê","Dạo phố trung tâm"]),
    (22,"can-tho","Cần Thơ","Theo nhịp sông nước miền Tây","nam","sinh-thai",400000,900000,2,
     "Những dòng sông và đời sống gắn với sông nước tạo nên nét riêng của Cần Thơ. Kết hợp trải nghiệm địa phương với các bữa ăn mang hương vị miền Tây.",
     ["Tìm hiểu chợ nổi Cái Răng","Dạo bến Ninh Kiều","Thử món ăn miền Tây"]),
    (23,"chau-doc","Châu Đốc","Khám phá một miền giao thoa","nam","di-san",400000,850000,2,
     "Cảnh quan sông nước và các không gian văn hóa tạo nên một điểm dừng nhiều trải nghiệm. Dành thời gian tìm hiểu đời sống địa phương và các món ăn đặc trưng.",
     ["Ngắm cảnh sông nước","Tìm hiểu văn hóa địa phương","Khám phá ẩm thực"]),
    (24,"ben-tre","Bến Tre","Về miền xanh của những hàng dừa","nam","sinh-thai",350000,750000,2,
     "Không gian vườn và sông rạch gợi ý một chuyến nghỉ gần thiên nhiên. Có thể tìm hiểu các sản phẩm từ dừa và trải nghiệm nhịp sống địa phương.",
     ["Dạo vườn dừa","Trải nghiệm sông rạch","Tìm hiểu nghề địa phương"]),
    (25,"con-dao","Côn Đảo","Một khoảng lặng giữa đại dương","nam","bien",800000,1700000,3,
     "Kết hợp thời gian bên biển với việc tìm hiểu lịch sử và cảnh quan đảo. Chuyến đi phù hợp với người muốn có những khoảng nghỉ nhẹ nhàng.",
     ["Ngắm cảnh biển đảo","Tìm hiểu di tích lịch sử","Khám phá thiên nhiên"]),
    (26,"dak-lak","Đắk Lắk","Chạm vào nhịp sống cao nguyên","trung","nui",450000,950000,3,
     "Không gian cao nguyên và văn hóa địa phương mang đến một góc nhìn khác cho hành trình. Có thể kết hợp khám phá thiên nhiên với câu chuyện về cà phê.",
     ["Tìm hiểu văn hóa cà phê","Ngắm cảnh cao nguyên","Khám phá ẩm thực địa phương"]),
    (27,"gia-lai","Gia Lai","Đi giữa những miền xanh","trung","nui",450000,950000,3,
     "Những cảnh quan cao nguyên và không gian rộng mở là cảm hứng cho chuyến đi. Hãy dành thời gian tìm hiểu văn hóa và thưởng thức những món ăn địa phương.",
     ["Ngắm cảnh Biển Hồ","Ghé quán cà phê","Tìm hiểu văn hóa địa phương"]),
    (28,"ta-dung","Tà Đùng","Một ngày nhìn ra hồ xanh","trung","sinh-thai",450000,1000000,2,
     "Cảnh quan mặt hồ và các triền đồi tạo nên không gian thích hợp để nghỉ ngơi, ngắm cảnh. Lựa chọn các điểm quan sát và dịch vụ phù hợp điều kiện thực tế.",
     ["Ngắm cảnh mặt hồ","Nghỉ ngơi giữa thiên nhiên","Khám phá cảnh quan cao nguyên"]),
    (29,"bac-ha","Bắc Hà","Sắc màu một miền vùng cao","bac","nui",400000,900000,2,
     "Bản làng và đời sống vùng cao mang đến nhiều câu chuyện cho hành trình. Có thể kết hợp ngắm cảnh với tìm hiểu văn hóa theo nhịp sống địa phương.",
     ["Tìm hiểu văn hóa vùng cao","Ghé chợ địa phương","Đi bộ ngắm cảnh"]),
    (30,"ly-son","Lý Sơn","Đi tìm sắc xanh của đảo","trung","bien",600000,1300000,3,
     "Cảnh quan đảo và các điểm nhìn ra biển tạo nên một hành trình nhiều cảm hứng. Dành thời gian tìm hiểu đời sống người dân và thưởng thức món ăn địa phương.",
     ["Ngắm cảnh đảo","Khám phá đời sống địa phương","Thưởng thức ẩm thực đảo"]),
]


def main():
    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    # Ghép tên cột với dữ liệu từng địa điểm rồi lưu danh mục JSON cho ứng dụng.
    columns = ["id","slug","name","subtitle","region","category","cost_min","cost_max",
               "days","description","highlights"]
    records = []
    for values in CATALOG:
        record = dict(zip(columns, values))  # Tạo một bản ghi có tên trường.
        record["image"] = record["slug"] + ".jpg"  # Ghép đúng tên tệp ảnh trong trang.
        records.append(record)
    (data_dir / "destinations.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")

    rng = random.Random(42)  # Cố định để có thể tái lập kết quả khi thuyết trình.
    # Các tuyến giả lập phản ánh giả thuyết đồng lựa chọn, không phải thống kê thật.
    # Mỗi mẫu gồm danh sách mã điểm đến và trọng số. Trọng số cao được chọn thường xuyên hơn.
    templates = [
        ([1,2,3],22), ([1,2,3,4],10), ([1,2,30],4), ([2,3,4],5),
        ([5,6,19],10), ([5,26,28],7), ([26,27,28],5),
        ([8,9,10],14), ([8,9,16],8), ([8,11,29],7),
        ([8,11,12],7), ([12,13,11],6), ([8,14,15],5),
        ([17,18,6],10), ([17,18,30],5), ([21,20,19],10),
        ([21,22,24],11), ([22,23,24],8), ([21,7,25],6), ([7,22,25],5),
    ]
    trip_rows = []
    for index in range(1,481):
        # Chọn một tuyến và tạo bản sao để thay đổi riêng cho chuyến này.
        template = list(rng.choices([t[0] for t in templates], weights=[t[1] for t in templates])[0])
        # Bỏ ngẫu nhiên một điểm ở một số tuyến dài. Mỗi chuyến vẫn giữ ít nhất hai điểm.
        if rng.random() < 0.25 and len(template) > 2:
            template.pop(rng.randrange(len(template)))
        # Một số chuyến đi xuyên vùng làm dữ liệu bớt cứng theo tuyến có sẵn.
        if rng.random() < 0.09:
            template.append(rng.randint(1,30))
        # Loại điểm trùng và ghi một dòng CSV cho mỗi điểm, cùng mã chuyến để dễ nhóm lại.
        for dest_id in sorted(set(template)):
            trip_rows.append({"trip_id":f"DEMO{index:04d}", "destination_id":dest_id})
    with (data_dir / "trips.csv").open("w",encoding="utf-8",newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["trip_id","destination_id"])
        writer.writeheader()
        writer.writerows(trip_rows)
    print(f"Đã tạo {len(records)} điểm đến, 480 chuyến mô phỏng, {len(trip_rows)} lượt chọn.")


if __name__ == "__main__":
    main()

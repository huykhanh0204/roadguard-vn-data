# ROADGUARD VN — kho DỮ LIỆU công khai (không chứa mã nguồn iOS)

**Chỉ có dữ liệu đã xác minh.** Ban đầu `data/hazards.json` rỗng, không có cảnh báo giả. `data/reviewed.csv` là nguồn của dữ liệu phát hành.

- Workflow `Publish reviewed hazards` chạy hằng ngày (best-effort) và khi sửa `data/reviewed.csv`. Dùng quyền ghi repo để commit JSON.
- Không tự lấy mọi điểm OSM thành cảnh báo. Ứng viên cần người xác minh chiều đường, tọa độ, hiệu lực và bằng chứng.
- File JSON công khai: `https://raw.githubusercontent.com/<username>/roadguard-vn-data/main/data/hazards.json`.
- Nếu không có thay đổi thực địa, nội dung không tự trở nên chính xác hơn dù workflow có chạy.
- Dữ liệu công khai phải tuân thủ điều khoản nguồn, ghi công OSM/ODbL khi sử dụng. Không đưa dữ liệu cá nhân, API token hay dữ liệu độc quyền vào repo Public.

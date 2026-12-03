from pathlib import Path

intro_py = '''import streamlit as st

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Inter:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap');

    [data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer {
        display: none !important;
    }
    .stApp {
        background-color: #fbfbfd !important;
    }
    .block-container {
        padding: 0 !important;
        max-width: 100% !important;
        margin: 0 !important;
    }

    /* Co gọn nút Khám phá ngay về đúng góc phải Header (không bị kéo dài ngang màn hình) */
    div[data-testid="stButton"] {
        position: fixed !important;
        top: 17px !important;
        right: 40px !important;
        width: auto !important;
        z-index: 9990 !important;
    }
    div[data-testid="stButton"] > button[kind="primary"] {
        width: auto !important;
        min-width: unset !important;
        border-radius: 9999px !important;
        padding: 0.52rem 1.4rem !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        letter-spacing: 0.01em !important;
        border: 1px solid rgba(56, 189, 248, 0.6) !important;
        background: linear-gradient(135deg, #123B68 0%, #1d5fa3 55%, #238D8A 100%) !important;
        color: #ffffff !important;
        box-shadow: 0 8px 24px -4px rgba(18, 59, 104, 0.48), 0 0 22px rgba(56, 189, 248, 0.45) !important;
        transition: transform 0.25s ease, box-shadow 0.25s ease !important;
    }
    div[data-testid="stButton"] > button[kind="primary"]:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 14px 30px -4px rgba(18, 59, 104, 0.62), 0 0 30px rgba(46, 139, 87, 0.55) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Nút chuyển trang native Streamlit -> mở thẳng http://localhost:8501/home
if st.button("Khám phá ngay →", type="primary", key="miq_enter_ws"):
    st.session_state["in_workspace"] = True
    st.switch_page("views/home.py")

st.html(
    """
    <style>
      .miq-lp {
        font-family: 'Inter', sans-serif;
        color: #0f172a;
        background-color: #fbfbfd;
        background-size: 56px 56px;
        background-image:
          linear-gradient(to right, rgba(18, 59, 104, 0.04) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(18, 59, 104, 0.04) 1px, transparent 1px);
        min-height: 100vh;
        overflow-x: hidden;
      }

      /* PURE CSS EDITORIAL PRELOADER (Tự chạy thanh tiến trình và kéo rèm sau 1.35s) */
      .miq-curtain {
        position: fixed;
        inset: 0;
        z-index: 9999;
        background: #0b192c;
        color: #f8fafc;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        padding: 2.5rem 3rem;
        animation: curtainLift 0.85s cubic-bezier(0.77, 0, 0.175, 1) 1.35s forwards;
        pointer-events: none;
      }
      @keyframes curtainLift {
        0%   { transform: translateY(0%); opacity: 1; }
        99%  { transform: translateY(-100%); opacity: 1; }
        100% { transform: translateY(-100%); opacity: 0; visibility: hidden; }
      }
      .miq-bar-track {
        width: 100%;
        height: 3px;
        background: rgba(255,255,255,0.14);
        border-radius: 999px;
        overflow: hidden;
      }
      .miq-bar-fill {
        height: 100%;
        width: 0%;
        background: linear-gradient(90deg, #38bdf8, #34d399);
        animation: barProgress 1.25s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }
      @keyframes barProgress {
        0%   { width: 0%; }
        60%  { width: 78%; }
        100% { width: 100%; }
      }

      /* HEADER 3 PHẦN */
      .miq-header {
        position: fixed;
        top: 0; left: 0; right: 0;
        height: 76px;
        z-index: 9980;
        background: rgba(251, 251, 253, 0.88);
        backdrop-filter: blur(12px);
        border-bottom: 1px solid rgba(226, 232, 240, 0.85);
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 40px;
      }
      .miq-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        text-decoration: none;
      }
      .miq-dot {
        width: 10px; height: 10px;
        border-radius: 50%;
        background: #2E8B57;
        box-shadow: 0 0 0 4px rgba(46, 139, 87, 0.18);
      }
      .miq-brand-name {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 800;
        font-size: 20px;
        color: #123B68;
        letter-spacing: -0.02em;
      }
      .miq-brand-sub {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        color: #64748b;
        letter-spacing: 0.08em;
      }
      .miq-nav {
        display: flex;
        align-items: center;
        gap: 32px;
      }
      .miq-nav a {
        font-size: 13.5px;
        font-weight: 500;
        color: #475569;
        text-decoration: none;
        transition: color 0.2s;
      }
      .miq-nav a:hover { color: #123B68; }

      /* HERO */
      .miq-hero {
        max-width: 1140px;
        margin: 0 auto;
        padding: 135px 24px 72px 24px;
        text-align: center;
      }
      .miq-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11.5px;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: #123B68;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 7px 16px;
        border-radius: 999px;
        margin-bottom: 28px;
        box-shadow: 0 2px 8px rgba(15,23,42,0.03);
      }
      .miq-h1 {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 800;
        font-size: clamp(44px, 7vw, 84px);
        line-height: 1.05;
        letter-spacing: -0.04em;
        margin: 0 0 24px 0;
        color: #0f172a;
      }
      .miq-h1-grad {
        background: linear-gradient(90deg, #123B68 0%, #2F6FA5 52%, #2E8B57 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
      }
      .miq-lead {
        max-width: 680px;
        margin: 0 auto 38px auto;
        font-size: 18px;
        line-height: 1.65;
        color: #475569;
        font-weight: 400;
      }

      /* SHOWCASE BUTTERFLY PREVIEW */
      .miq-showcase {
        max-width: 920px;
        margin: 0 auto;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 24px;
        padding: 28px 32px;
        box-shadow: 0 24px 50px -15px rgba(15, 23, 42, 0.08);
        text-align: left;
      }
      .miq-sc-head {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding-bottom: 14px;
        margin-bottom: 20px;
        border-bottom: 1px solid #f1f5f9;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11.5px;
      }
      .miq-bf-row {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 16px;
        align-items: center;
        margin-bottom: 14px;
      }
      .miq-bf-left {
        display: flex;
        justify-content: flex-end;
        align-items: center;
        gap: 10px;
        padding-right: 14px;
        border-right: 2px solid #cbd5e1;
      }
      .miq-bf-right {
        display: flex;
        align-items: center;
        gap: 10px;
        padding-left: 6px;
      }

      /* MARQUEE */
      .miq-marquee-wrap {
        border-top: 1px solid #e2e8f0;
        border-bottom: 1px solid #e2e8f0;
        background: #ffffff;
        padding: 16px 0;
        overflow: hidden;
        white-space: nowrap;
      }
      .miq-marquee-track {
        display: inline-block;
        animation: miqScroll 26s linear infinite;
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        letter-spacing: 0.18em;
        color: #64748b;
      }
      @keyframes miqScroll {
        0%   { transform: translateX(0); }
        100% { transform: translateX(-50%); }
      }

      /* SECTIONS */
      .miq-sec {
        max-width: 1140px;
        margin: 0 auto;
        padding: 88px 24px;
      }
      .miq-grid-2 {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
        gap: 48px;
        align-items: center;
      }
      .miq-eyebrow {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        font-weight: 600;
        color: #123B68;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        margin-bottom: 12px;
      }
      .miq-h2 {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 800;
        font-size: clamp(28px, 4vw, 42px);
        line-height: 1.15;
        letter-spacing: -0.03em;
        color: #0f172a;
        margin: 0 0 18px 0;
      }
      .miq-card:empty, div.miq-card:empty { display: none !important; margin: 0 !important; padding: 0 !important; border: none !important; }
.miq-card-box {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 20px;
        padding: 26px;
        box-shadow: 0 16px 36px -12px rgba(15,23,42,0.06);
      }

      /* 3 STAGGERED CARDS */
      .miq-cards-3 {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
        gap: 24px;
        margin-top: 36px;
      }
      .miq-stat-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 22px;
        padding: 30px;
        box-shadow: 0 12px 30px -10px rgba(15,23,42,0.05);
        transition: transform 0.3s ease;
      }
      .miq-stat-card:hover { transform: translateY(-6px); }
      .miq-stat-card:nth-child(1) { margin-top: 0px; }
      .miq-stat-card:nth-child(2) { margin-top: 22px; }
      .miq-stat-card:nth-child(3) { margin-top: 44px; }
    </style>

    <div class="miq-lp" id="top">
      <!-- 1. PURE CSS PRELOADER -->
      <div class="miq-curtain">
        <div style="display:flex; justify-content:space-between; font-family:'JetBrains Mono',monospace; font-size:12px; color:#94a3b8;">
          <span style="color:#ffffff; font-weight:600;">● MARGINIQ PROFITABILITY ENGINE</span>
          <span>SHOPEE · TIKTOK SHOP · SKU AUDIT</span>
        </div>
        <div>
          <div style="font-family:'JetBrains Mono',monospace; font-size:12px; color:#38bdf8; letter-spacing:0.12em; text-transform:uppercase; margin-bottom:10px;">
            Đang đồng bộ mô hình bóc tách lợi nhuận thực tế...
          </div>
          <div style="font-family:'Plus Jakarta Sans',sans-serif; font-weight:800; font-size:54px; letter-spacing:-0.03em; color:#ffffff;">
            MarginIQ <span style="font-size:24px; color:#34d399; font-family:'JetBrains Mono',monospace;">READY</span>
          </div>
        </div>
        <div>
          <div class="miq-bar-track"><div class="miq-bar-fill"></div></div>
          <div style="display:flex; justify-content:space-between; font-family:'JetBrains Mono',monospace; font-size:11px; color:#94a3b8; margin-top:10px;">
            <span>CƠ CHẾ ĐỐI SOÁT: CHỈ GHI NHẬN KHI ĐỦ BẰNG CHỨNG</span>
            <span>ZERO-GUESSWORK ACCOUNTING</span>
          </div>
        </div>
      </div>

      <!-- 2. HEADER 3 PHẦN -->
      <header class="miq-header">
        <a class="miq-brand" href="#top">
          <span class="miq-dot"></span>
          <span class="miq-brand-name">MarginIQ</span>
          <span class="miq-brand-sub">/ PROFITABILITY INTELLIGENCE</span>
        </a>
        <nav class="miq-nav">
          <a href="#boc-tach">Bóc tách chi phí</a>
          <a href="#triet-ly">Triết lý</a>
          <a href="#da-kenh">Đối chiếu đa kênh</a>
          <a href="#nang-luc">Năng lực</a>
        </nav>
        <div style="width:170px;"></div>
      </header>

      <!-- 3. HERO SECTION -->
      <section class="miq-hero">
        <div class="miq-pill">
          <span style="width:7px; height:7px; border-radius:50%; background:#2E8B57;"></span>
          Hệ thống chẩn đoán lợi nhuận thương mại điện tử đa kênh
        </div>
        <h1 class="miq-h1">
          Doanh thu ảo.<br/>
          <span class="miq-h1-grad">Lợi nhuận thực tế.</span>
        </h1>
        <p class="miq-lead">
          Bóc tách từng đồng phí hoa hồng, phí vận chuyển, trợ giá và giá vốn trên từng mã SKU giữa <strong>Shopee</strong> và <strong>TikTok Shop</strong>. Phát hiện ngay sản phẩm đang âm thầm bào mòn dòng tiền của cửa hàng.
        </p>

        <!-- PREVIEW BIỂU ĐỒ CÁNH BƯỚM -->
        <div class="miq-showcase">
          <div class="miq-sc-head">
            <span style="color:#123B68; font-weight:600;">● BUTTERFLY PROFIT MATRIX · KỲ PHÂN TÍCH 11/2026</span>
            <span style="color:#64748b;">10 SKU · 7 NGUỒN DỮ LIỆU</span>
          </div>
          <div style="display:flex; justify-content:space-between; font-family:'JetBrains Mono',monospace; font-size:11px; margin-bottom:14px;">
            <span style="color:#C43D4B; font-weight:700;">← TOP SKU HAO HỤT LỢI NHUẬN</span>
            <span style="color:#2E8B57; font-weight:700;">TOP SKU ĐÓNG GÓP LỢI NHUẬN →</span>
          </div>
          <div class="miq-bf-row">
            <div class="miq-bf-left">
              <span style="font-size:12px; color:#334155;">Túi tote canvas (TT-003)</span>
              <span style="font-family:'JetBrains Mono',monospace; font-size:12px; font-weight:700; color:#C43D4B;">-411.400đ</span>
              <div style="width:95px; height:12px; background:#C43D4B; border-radius:4px 0 0 4px;"></div>
            </div>
            <div class="miq-bf-right">
              <div style="width:185px; height:12px; background:#2E8B57; border-radius:0 4px 4px 0;"></div>
              <span style="font-family:'JetBrains Mono',monospace; font-size:12px; font-weight:700; color:#2E8B57;">+3.199.000đ</span>
              <span style="font-size:12px; color:#334155;">Giày sneaker nữ (TT-002)</span>
            </div>
          </div>
          <div class="miq-bf-row" style="margin-bottom:0;">
            <div class="miq-bf-left">
              <span style="font-size:12px; color:#94a3b8; font-style:italic;">Không còn SKU âm khác trong kỳ</span>
            </div>
            <div class="miq-bf-right">
              <div style="width:142px; height:12px; background:#2E8B57; opacity:0.82; border-radius:0 4px 4px 0;"></div>
              <span style="font-family:'JetBrains Mono',monospace; font-size:12px; font-weight:700; color:#2E8B57;">+2.414.900đ</span>
              <span style="font-size:12px; color:#334155;">Bình giữ nhiệt (SP-102)</span>
            </div>
          </div>
        </div>
      </section>

      <!-- 4. INFINITE MARQUEE -->
      <div class="miq-marquee-wrap">
        <div class="miq-marquee-track">
          SHOPEE SELLER CENTER &nbsp;•&nbsp; TIKTOK SHOP FINANCE &nbsp;•&nbsp; SKU WATERFALL DIAGNOSTICS &nbsp;•&nbsp; BUTTERFLY PROFIT MATRIX &nbsp;•&nbsp; ZERO-GUESSWORK ACCOUNTING &nbsp;•&nbsp; CROSS-CHANNEL PARITY &nbsp;•&nbsp;
          SHOPEE SELLER CENTER &nbsp;•&nbsp; TIKTOK SHOP FINANCE &nbsp;•&nbsp; SKU WATERFALL DIAGNOSTICS &nbsp;•&nbsp; BUTTERFLY PROFIT MATRIX &nbsp;•&nbsp; ZERO-GUESSWORK ACCOUNTING &nbsp;•&nbsp; CROSS-CHANNEL PARITY &nbsp;•&nbsp;
        </div>
      </div>

      <!-- 5. SECTION BÓC TÁCH CHI PHÍ -->
      <section class="miq-sec" id="boc-tach">
        <div class="miq-grid-2">
          <div>
            <div class="miq-eyebrow">01 / CẤU TRÚC THÁC NƯỚC LỢI NHUẬN</div>
            <h2 class="miq-h2">Bóc tách từng lớp phí.<br/>Nhìn thấu điểm rò rỉ.</h2>
            <p style="font-size:16px; line-height:1.7; color:#475569; margin-bottom:20px;">
              MarginIQ truy vết dòng chảy số học từ Doanh thu hợp lệ qua Giá vốn hiện hành, Phí hoa hồng sàn, Phí vận chuyển người bán chịu và Voucher tài trợ để tính ra Lợi nhuận ròng thực tế của từng SKU.
            </p>
            <div style="font-size:14px; color:#1e293b; line-height:2;">
              <div>✓ Tách bạch chi phí cấp SKU và chi phí dùng chung toàn gian hàng.</div>
              <div>✓ Cảnh báo tự động khi tỷ trọng phí vượt ngưỡng cấu hình.</div>
              <div>✓ Không tự mặc định bằng 0 khi thiếu giá vốn — minh bạch tuyệt đối.</div>
            </div>
          </div>
          <div class="miq-card-box">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; padding-bottom:12px; border-bottom:1px solid #f1f5f9;">
              <span style="font-family:'JetBrains Mono',monospace; font-size:12px; color:#64748b; font-weight:600;">sku_waterfall_audit.log</span>
              <span style="background:#fef2f2; color:#C43D4B; font-size:11px; font-weight:700; padding:3px 10px; border-radius:999px;">SKU CẦN CHÚ Ý</span>
            </div>
            <div style="font-family:'JetBrains Mono',monospace; font-size:12.5px; display:flex; flex-direction:column; gap:12px;">
              <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:12px; padding:14px;">
                <div style="display:flex; justify-content:space-between; font-weight:700;"><span>[+] Doanh thu hợp lệ</span><span style="color:#123B68;">+2.420.000đ</span></div>
                <div style="font-size:11px; color:#64748b; margin-top:4px;">22 đơn thành công · Đã loại trừ hoàn/hủy</div>
              </div>
              <div style="background:#fef2f2; border:1px solid #fecaca; border-radius:12px; padding:14px; margin-left:16px;">
                <div style="display:flex; justify-content:space-between; font-weight:700;"><span>[-] Giá vốn &amp; Phí vận hành</span><span style="color:#C43D4B;">-2.831.400đ</span></div>
                <div style="font-size:11px; color:#7f1d1d; margin-top:4px;">Giá vốn 87,3% · Hoa hồng 17,0% · Vận chuyển 12,7%</div>
              </div>
              <div style="background:#0f172a; color:#ffffff; border-radius:12px; padding:14px; margin-left:32px;">
                <div style="display:flex; justify-content:space-between; font-weight:700;"><span>[=] Lợi nhuận ròng thực tế</span><span style="color:#fb7185;">-411.400đ (-17,0%)</span></div>
                <div style="font-size:11px; color:#94a3b8; margin-top:4px;">Đề xuất ưu tiên 1: Kiểm tra lại Unit Cost &amp; trọng lượng gói hàng</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- 6. MANIFESTO -->
      <section id="triet-ly" style="background:#ffffff; border-top:1px solid #e2e8f0; border-bottom:1px solid #e2e8f0; padding:84px 24px; text-align:center;">
        <div style="max-width:880px; margin:0 auto;">
          <div class="miq-eyebrow" style="margin-bottom:20px;">Triết lý thiết kế — Manifesto</div>
          <blockquote style="font-family:'Plus Jakarta Sans',sans-serif; font-weight:700; font-size:clamp(24px, 3.6vw, 40px); line-height:1.38; color:#0f172a; margin:0;">
            “Tăng trưởng doanh thu sẽ trở nên vô nghĩa nếu mỗi đơn hàng bán ra đều âm thầm bào mòn biên lợi nhuận. <span style="color:#123B68;">MarginIQ</span> giúp nhà bán hàng ra quyết định dựa trên bằng chứng số học minh bạch đến từng SKU.”
          </blockquote>
        </div>
      </section>

      <!-- 7. ĐỐI CHIẾU ĐA KÊNH & 3 THẺ NĂNG LỰC -->
      <section class="miq-sec" id="da-kenh">
        <div class="miq-grid-2">
          <div class="miq-card-box">
            <div style="font-family:'JetBrains Mono',monospace; font-size:12px; font-weight:700; color:#123B68; margin-bottom:16px;">CROSS-CHANNEL PARITY · SHOPEE VS TIKTOK</div>
            <div style="margin-bottom:16px;">
              <div style="display:flex; justify-content:space-between; font-size:13px; font-weight:600; margin-bottom:6px;">
                <span>Áo thun basic cotton (TikTok · TT-001)</span>
                <span style="color:#2E8B57;">Biên 54,2%</span>
              </div>
              <div style="height:10px; background:#e2e8f0; border-radius:999px;"><div style="width:82%; height:100%; background:#2E8B57; border-radius:999px;"></div></div>
            </div>
            <div>
              <div style="display:flex; justify-content:space-between; font-size:13px; font-weight:600; margin-bottom:6px;">
                <span>Áo thun basic cotton (Shopee · SP-101)</span>
                <span style="color:#2F6FA5;">Biên 41,8%</span>
              </div>
              <div style="height:10px; background:#e2e8f0; border-radius:999px;"><div style="width:64%; height:100%; background:#2F6FA5; border-radius:999px;"></div></div>
            </div>
          </div>
          <div>
            <div class="miq-eyebrow">02 / SO SÁNH NGANG HÀNG ĐA KÊNH</div>
            <h2 class="miq-h2">Cùng một sản phẩm.<br/>Khác biệt hiệu quả kênh.</h2>
            <p style="font-size:16px; line-height:1.7; color:#475569;">
              Ánh xạ mã sản phẩm nội bộ xuyên suốt các gian hàng để so sánh trực diện giá bán thực thu, tỷ trọng phí sàn và biên lợi nhuận ròng giữa Shopee và TikTok Shop.
            </p>
          </div>
        </div>

        <div id="nang-luc" style="margin-top:88px;">
          <div class="miq-eyebrow">Hiệu năng &amp; Chuẩn mực</div>
          <h2 class="miq-h2">Năng Lực Chẩn Đoán</h2>
          <div class="miq-cards-3">
            <div class="miq-stat-card">
              <div style="font-family:'JetBrains Mono',monospace; font-size:11.5px; color:#123B68; font-weight:700; margin-bottom:20px;">BỘ QUY TẮC CHẨN ĐOÁN</div>
              <div style="font-family:'Plus Jakarta Sans',sans-serif; font-size:56px; font-weight:800; line-height:1; margin-bottom:14px;">09<span style="font-size:26px; color:#2E8B57;"> rules</span></div>
              <p style="font-size:14px; color:#475569; line-height:1.6;">Tự động phát hiện thua lỗ ròng, giá vốn cao, vượt ngưỡng phí và chênh lệch đa kênh.</p>
            </div>
            <div class="miq-stat-card">
              <div style="font-family:'JetBrains Mono',monospace; font-size:11.5px; color:#123B68; font-weight:700; margin-bottom:20px;">ĐỘ MINH BẠCH DỮ LIỆU</div>
              <div style="font-family:'Plus Jakarta Sans',sans-serif; font-size:56px; font-weight:800; line-height:1; margin-bottom:14px;">100<span style="font-size:28px; color:#2F6FA5;">%</span></div>
              <p style="font-size:14px; color:#475569; line-height:1.6;">Truy vết ngược mọi con số về từng tệp báo cáo gốc và từng đơn hàng thực tế.</p>
            </div>
            <div class="miq-stat-card">
              <div style="font-family:'JetBrains Mono',monospace; font-size:11.5px; color:#123B68; font-weight:700; margin-bottom:20px;">ĐA KÊNH HỢP NHẤT</div>
              <div style="font-family:'Plus Jakarta Sans',sans-serif; font-size:56px; font-weight:800; line-height:1; margin-bottom:14px;">02<span style="font-size:28px; color:#123B68;"> sàn</span></div>
              <p style="font-size:14px; color:#475569; line-height:1.6;">Hợp nhất dữ liệu Shopee và TikTok Shop trên một không gian phân tích duy nhất.</p>
            </div>
          </div>
        </div>
      </section>

      <footer style="border-top:1px solid #e2e8f0; background:#ffffff; padding:28px 40px; display:flex; justify-content:space-between; flex-wrap:wrap; gap:12px; font-family:'JetBrains Mono',monospace; font-size:12px; color:#64748b;">
        <div>© 2026 MarginIQ · Capstone Project 2 (Nhóm 44).</div>
        <div>Bấm nút "Khám phá ngay →" ở góc trên bên phải để mở Không Gian Phân Tích.</div>
      </footer>
    </div>
    """
)
'''

Path("views/intro.py").write_text(intro_py, encoding="utf-8")
print("DONE_PURE_CSS_INTRO_AND_BUTTON")

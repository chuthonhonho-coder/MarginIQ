from pathlib import Path

# ==============================================================================
# 1. GHI ĐÈ CHUẨN XÁC VIEWS/INTRO.PY (1 nút duy nhất căn giữa phía trên, ẩn lúc Preloader)
# ==============================================================================
intro_py = '''import re
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.markdown(
    """
    <style>
    [data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer {
        display: none !important;
    }
    html, body, .stApp, [data-testid="stAppViewContainer"], .main {
        overflow: hidden !important;
        height: 100vh !important;
        width: 100vw !important;
        margin: 0 !important;
        padding: 0 !important;
        background-color: #fbfbfd !important;
    }
    .block-container {
        padding: 0 !important;
        max-width: 100vw !important;
        margin: 0 !important;
        overflow: hidden !important;
    }
    iframe {
        border: none !important;
        display: block !important;
        width: 100vw !important;
        height: 100vh !important;
        overflow-x: hidden !important;
    }

    /* Ẩn hoàn toàn trong 1.5s đầu lúc Preloader chạy, chỉ hiện mượt sau khi màn kéo lên */
    @keyframes revealTopCta {
        0%, 88% { opacity: 0; pointer-events: none; transform: translate(-50%, -8px); }
        100%    { opacity: 1; pointer-events: auto; transform: translate(-50%, 0); }
    }
    div[data-testid="stButton"] {
        position: fixed !important;
        top: 22px !important;
        left: 50% !important;
        bottom: auto !important;
        right: auto !important;
        transform: translateX(-50%) !important;
        width: auto !important;
        z-index: 9998 !important;
        animation: revealTopCta 1.65s ease forwards !important;
    }
    div[data-testid="stButton"] > button[kind="primary"] {
        width: auto !important;
        border-radius: 9999px !important;
        padding: 0.72rem 1.85rem !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        font-weight: 700 !important;
        font-size: 14px !important;
        letter-spacing: 0.01em !important;
        border: 1px solid rgba(56, 189, 248, 0.65) !important;
        background: linear-gradient(135deg, #123B68 0%, #1d5fa3 55%, #238D8A 100%) !important;
        color: #ffffff !important;
        box-shadow: 0 10px 28px -4px rgba(18, 59, 104, 0.48), 0 0 22px rgba(56, 189, 248, 0.42) !important;
        transition: transform 0.25s ease, box-shadow 0.25s ease !important;
    }
    div[data-testid="stButton"] > button[kind="primary"]:hover {
        transform: translateY(-2px) scale(1.02) !important;
        box-shadow: 0 16px 34px -4px rgba(18, 59, 104, 0.62), 0 0 30px rgba(46, 139, 87, 0.52) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if st.button("Khám phá không gian phân tích ↗", type="primary", key="miq_enter_ws_direct"):
    st.session_state["in_workspace"] = True
    st.switch_page("views/home.py")

raw_html = Path("landing.html").read_text(encoding="utf-8")

# Xóa các nút CTA bên trong iframe để không trùng lặp
raw_html = re.sub(
    r'<(?:button|a)[^>]*class="[^"]*btn-explore-glow[^"]*"[^>]*>.*?</(?:button|a)>',
    '',
    raw_html,
    flags=re.DOTALL,
)
raw_html = raw_html.replace('class="w-full pt-4"', 'class="w-full pt-14"')

components.html(raw_html, height=900, scrolling=True)
'''
Path("views/intro.py").write_text(intro_py, encoding="utf-8")

# ==============================================================================
# 2. VÁ SẠCH TOÀN BỘ <SCRIPT> TRONG LANDING.HTML ĐỂ CHẠY ĐỦ PRELOADER & PARALLAX
# ==============================================================================
p_html = Path("landing.html")
html = p_html.read_text(encoding="utf-8")

# Cắt bỏ mọi thứ từ thẻ <script> cuối cùng tới </body> và thay bằng bộ script chuẩn 100%
idx_main_end = html.rfind("</main>")
if idx_main_end != -1:
    clean_script = """
  <script>
    // 1. Preloader chạy số 00% -> 100% mượt mà
    (function runPreloader() {
      const preloader = document.getElementById('miq-preloader');
      const pctEl = document.getElementById('loader-percent');
      const barEl = document.getElementById('loader-bar');
      const statusEl = document.getElementById('loader-status');
      const steps = [
        { p: 28, txt: "Nạp cấu trúc danh mục SKU & giá vốn hiện hành..." },
        { p: 64, txt: "Đối soát phí sàn Shopee & TikTok Shop..." },
        { p: 92, txt: "Khởi tạo biểu đồ cánh bướm & thác nước lợi nhuận..." },
        { p: 100, txt: "Hoàn tất. Sẵn sàng hiển thị." }
      ];
      let cur = 0;
      const timer = setInterval(() => {
        cur += Math.floor(Math.random() * 14) + 9;
        if (cur >= 100) cur = 100;
        if (pctEl) pctEl.textContent = String(cur).padStart(2, '0');
        if (barEl) barEl.style.width = cur + '%';
        const st = steps.find(s => cur <= s.p) || steps[steps.length - 1];
        if (statusEl) statusEl.textContent = st.txt;
        if (cur === 100) {
          clearInterval(timer);
          setTimeout(() => {
            if (preloader) preloader.classList.add('loaded');
          }, 260);
        }
      }, 55);
    })();

    // 2. Dynamic Multi-Tier Parallax & Scroll-Scrub Word Highlight Engine
    document.addEventListener('DOMContentLoaded', () => {
      const heroContainer = document.getElementById('hero-interactive-container');
      const heroCard1 = document.getElementById('hero-card-1');
      const heroCard2 = document.getElementById('hero-card-2');

      if (heroContainer) {
        heroContainer.addEventListener('mousemove', (e) => {
          if (window.innerWidth < 640) return;
          const rect = heroContainer.getBoundingClientRect();
          const x = (e.clientX - rect.left) / rect.width - 0.5;
          const y = (e.clientY - rect.top) / rect.height - 0.5;
          if (heroCard1) heroCard1.style.transform = `translate3d(${x * 24}px, ${y * 24}px, 0)`;
          if (heroCard2) heroCard2.style.transform = `translate3d(${x * -28}px, ${y * -28}px, 0)`;
        });
        heroContainer.addEventListener('mouseleave', () => {
          if (heroCard1) heroCard1.style.transform = 'translate3d(0, 0, 0)';
          if (heroCard2) heroCard2.style.transform = 'translate3d(0, 0, 0)';
        });
      }

      const multiTierElements = document.querySelectorAll('.px-heading, .px-copy, .px-list, .px-card, .parallax-layer');
      const staggerContainer = document.getElementById('staggered-cards-container');
      const staggerCards = document.querySelectorAll('.parallax-stagger-card');
      const scrollWords = document.querySelectorAll('.scroll-word');

      const tierStates = Array.from(multiTierElements).map(() => ({ currentY: 0, targetY: 0 }));
      const cardStates = Array.from(staggerCards).map(() => ({ currentY: 0, targetY: 0 }));

      function renderLoop() {
        const viewportHeight = window.innerHeight || 800;
        const isDesktop = window.innerWidth >= 768;
        const parallaxScale = isDesktop ? 1 : 0.25;

        multiTierElements.forEach((el, index) => {
          const speed = parseFloat(el.getAttribute('data-speed')) || 0;
          const rect = el.getBoundingClientRect();
          const totalDistance = viewportHeight + (rect.height || 300);
          let progress = Math.max(0, Math.min(1, (viewportHeight - rect.top) / totalDistance));

          let nonlinearFactor;
          if (progress < 0.5) {
            const localNorm = progress / 0.5;
            nonlinearFactor = (Math.pow(localNorm, 1.25) - 1) * 0.5;
          } else {
            const localNorm = (progress - 0.5) / 0.5;
            nonlinearFactor = Math.pow(localNorm, 2.2);
          }

          const targetOffset = nonlinearFactor * speed * 280 * parallaxScale;
          const state = tierStates[index];
          state.currentY += (targetOffset - state.currentY) * 0.12;
          el.style.transform = `translate3d(0, ${state.currentY.toFixed(2)}px, 0)`;
        });

        if (staggerContainer) {
          const containerRect = staggerContainer.getBoundingClientRect();
          const triggerThreshold = viewportHeight * 0.72;
          const distIntoTrigger = triggerThreshold - containerRect.top;

          staggerCards.forEach((card, idx) => {
            const speedMultiplier = (parseFloat(card.getAttribute('data-card-speed')) || 0.1) * (isDesktop ? 1 : 0.15);
            const baseOffset = (parseFloat(card.getAttribute('data-base-offset')) || 0) * (isDesktop ? 1 : 0);
            const state = cardStates[idx];

            if (distIntoTrigger > 0) {
              const triggerActivation = Math.min(1, distIntoTrigger / (viewportHeight * 0.3));
              state.targetY = (baseOffset * triggerActivation) + (-distIntoTrigger * speedMultiplier);
            } else {
              state.targetY = 0;
            }

            state.currentY += (state.targetY - state.currentY) * 0.1;
            card.style.transform = `translate3d(0, ${state.currentY.toFixed(2)}px, 0)`;
          });
        }

        const triggerLine = viewportHeight * 0.65;
        let lastHighlightedIdx = -1;
        scrollWords.forEach((word, i) => {
          const rect = word.getBoundingClientRect();
          if (rect.top + rect.height * 0.5 < triggerLine) {
            word.classList.add('highlighted');
            lastHighlightedIdx = i;
          } else {
            word.classList.remove('highlighted', 'highlighted-lead');
          }
        });
        if (lastHighlightedIdx >= 0) {
          scrollWords.forEach((word, i) => {
            word.classList.toggle('highlighted-lead', i === lastHighlightedIdx);
          });
        }

        requestAnimationFrame(renderLoop);
      }
      requestAnimationFrame(renderLoop);
    });
  </script>
</body>
</html>"""
    html = html[: idx_main_end + len("</main>")] + "\n" + clean_script
    p_html.write_text(html, encoding="utf-8")

# Xóa các file nháp gây nhầm lẫn nếu có
for tmp in ("views/intro_2.py", "views/intro_3.py", "views/intro_4.py", "landing_2.html"):
    p_tmp = Path(tmp)
    if p_tmp.exists():
        p_tmp.unlink()

print("SYNC_COMPLETE_100_PERCENT")

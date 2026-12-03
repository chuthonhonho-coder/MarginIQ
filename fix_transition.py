from pathlib import Path

p = Path("landing.html")
txt = p.read_text(encoding="utf-8")

old_fn = """    function enterWorkspace() {
      const curtain = document.getElementById('miq-transition-curtain');
      curtain.classList.add('active');
      setTimeout(() => {
        window.top.location.href = "/?workspace=1";
      }, 720);
    }"""

new_fn = """    function enterWorkspace() {
      const curtain = document.getElementById('miq-transition-curtain');
      curtain.classList.add('active');
      setTimeout(() => {
        const targetUrl = window.location.origin + "/?workspace=1";
        try {
          window.top.location.assign(targetUrl);
        } catch (e) {
          const a = document.createElement('a');
          a.href = targetUrl;
          a.target = '_top';
          document.body.appendChild(a);
          a.click();
        }
      }, 650);
    }"""

assert old_fn in txt, "Không tìm thấy hàm enterWorkspace"
p.write_text(txt.replace(old_fn, new_fn), encoding="utf-8")
print("FIXED_WORKSPACE_TRANSITION")

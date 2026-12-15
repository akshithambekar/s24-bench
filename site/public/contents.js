// Adapted from Henrik66/verity, site/public/bench (Apache-2.0). Modified for s24 Bench trading data, December 2026. See Apache-2.0.txt.
(() => {
  const $ = (id) => document.getElementById(id);
  const heads = [...document.querySelectorAll("main h2")].map((h) => ({
    id: h.id,
    txt: h.textContent,
  }));
  /* contents rail, with the current section lit */
  if (heads.length >= 2) {
    $("toc").innerHTML =
      "<ol>" +
      heads.map((h) => `<li><a href="#${h.id}">${h.txt}</a></li>`).join("") +
      "</ol>";
    /* narrow screens: a sticky menu at the top naming the current section */
    const mt = $("mtoc");
    mt.innerHTML = `<button type="button" aria-expanded="false"><span>Contents</span><span class="cur"></span></button><ol hidden>${heads.map((h) => `<li><a href="#${h.id}">${h.txt}</a></li>`).join("")}</ol>`;
    const mb = mt.querySelector("button"),
      ml = mt.querySelector("ol");
    mb.addEventListener("click", () => {
      ml.hidden = !ml.hidden;
      mb.setAttribute("aria-expanded", !ml.hidden);
    });
    ml.addEventListener("click", (e) => {
      if (e.target.closest("a")) {
        ml.hidden = true;
        mb.setAttribute("aria-expanded", false);
      }
    });
    const mlinks = [...ml.querySelectorAll("a")];
    const links = [...$("toc").querySelectorAll("a")];
    const hs = heads.map((h) => $(h.id));
    const toc = $("toc"),
      list = toc.querySelector("ol");
    const spy = () => {
      const tr = list.getBoundingClientRect();
      const over = [...document.querySelectorAll("#content .wide")].some(
        (w) => {
          const r = w.getBoundingClientRect();
          return r.left < tr.right && r.top < tr.bottom && r.bottom > tr.top;
        },
      );
      toc.classList.toggle("hide", over);
      let k = 0;
      /* the current section is the last heading that has reached the top band; a short section stays current
           even when the next heading is already on screen */
      const line = Math.min(140, innerHeight * 0.35);
      hs.forEach((h, i) => {
        if (h.getBoundingClientRect().top < line) k = i;
      });
      if (scrollY + innerHeight >= document.documentElement.scrollHeight - 2)
        k = hs.length - 1;
      links.forEach((a, i) => a.classList.toggle("on", i === k));
      mlinks.forEach((a, i) => a.classList.toggle("on", i === k));
      mt.querySelector(".cur").innerHTML =
        hs[0].getBoundingClientRect().top < line ? heads[k].txt : "";
    };
    new ResizeObserver(spy).observe($("content"));
    addEventListener("scroll", spy, { passive: true });
    spy();
  }
})();
// Review deployments include the narrated cut. The source checkout keeps a linked still.
fetch("/study.mp4", { method: "HEAD" })
  .then((response) => {
    if (
      !response.ok ||
      !response.headers.get("content-type")?.startsWith("video/")
    )
      return;
    const box = document.querySelector(".demo-video");
    box.querySelector(".figure-img").innerHTML =
      '<video controls playsinline preload="none" poster="/study.jpg" aria-label="s24 Bench study walkthrough" src="/study.mp4"><track kind="captions" src="/study.vtt" srclang="en" label="English"></video>';
    box
      .querySelector("figcaption")
      .prepend("Study walkthrough · 2 min 39 sec. ");
  })
  .catch(() => {});

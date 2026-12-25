// The worksheet belongs to the learner. Only explicit self-checks live here.
(() => {
  const root = document.documentElement
  root.classList.add("js")
  const storageKey = "learndocker.tasks"
  const notice = document.querySelector("[data-notice]")
  const unavailable = () => {
    notice.hidden = false
    notice.textContent = "此瀏覽器無法儲存進度。仍可閱讀與下載，勾選只在本頁有效。"
  }
  const ids = Array.from({length: 18}, (_, i) => "lab" + (Math.floor(i / 6) + 1) + "-" + (i % 6 + 1))
  const tasks = document.querySelectorAll("[data-task]")
  // The thirteen evidence items are distinct from completing the six milestones.
  const evidence = [...document.querySelectorAll("article li")].filter(li => li.textContent.startsWith("[ ] "))
  const counter = document.createElement("p")
  if (evidence.length) {
    counter.dataset.evidenceCount = ""
    counter.setAttribute("aria-live", "polite")
    const list = evidence[0].parentElement
    list.classList.add("evidence")
    list.before(counter)
  }
  const checks = evidence.map((li, index) => {
    const label = document.createElement("label")
    const check = document.createElement("input")
    check.type = "checkbox"
    check.dataset.evidence = "evidence-" + index
    label.append(check, li.textContent.slice(4))
    li.replaceChildren(label)
    return check
  })
  const known = new Set([...ids, ...Array.from({length:13}, (_, i) => "evidence-" + i)])
  let completed = new Set()
  function read() {
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey) || "[]")
      completed = new Set(Array.isArray(saved) ? saved.filter(id => known.has(id)) : [])
    } catch { unavailable() }
  }
  function render() {
    const total = ids.filter(id => completed.has(id)).length
    document.querySelector("[data-count]").textContent = total + " / " + ids.length
    root.style.setProperty("--angle", (total / ids.length * 360) + "deg")
    for (const check of checks) check.checked = completed.has(check.dataset.evidence)
    counter.textContent = "自行核對證據　" + checks.filter(check => check.checked).length + " / " + checks.length
    for (const task of tasks) task.checked = completed.has(task.dataset.task)
    document.querySelectorAll("[data-for]").forEach(link => {
      link.classList.toggle("done", completed.has(link.dataset.for))
    })
    document.querySelectorAll("[data-lab]").forEach(link => {
      const count = [...completed].filter(id => id.startsWith(link.dataset.lab + "-")).length
      link.querySelector("progress").value = count
      link.querySelector("b").textContent = count + " / 6"
    })
    const resume = document.querySelector("[data-resume]")
    if (resume) {
      const next = ids.find(id => !completed.has(id))
      resume.querySelector("span").textContent = !next ? "前往評量" : total ? "繼續學習" : "開始學習"
      if (!next) resume.href = "transfer.html"
      else {
        const [lab, number] = next.split("-")
        resume.href = lab + ".html" + (number === "1" ? "" : "#task-" + number)
      }
    }
  }
  function refresh() { read(); render() }
  refresh()
  window.addEventListener("pageshow", event => { if (event.persisted) refresh() })
  window.addEventListener("storage", event => { if (event.key === storageKey || !event.key) refresh() })
  for (const task of [...tasks, ...checks]) task.addEventListener("change", () => {
    const id = task.dataset.task || task.dataset.evidence
    if (task.checked) completed.add(id)
    else completed.delete(id)
    try { localStorage.setItem(storageKey, JSON.stringify([...completed])) }
    catch { unavailable() }
    render()
  })

  for (const code of document.querySelectorAll("pre > code")) {
    const wrapper = document.createElement("div")
    wrapper.className = "code"
    const pre = code.parentElement
    pre.before(wrapper)
    wrapper.append(pre)
    const button = document.createElement("button")
    button.type = "button"
    button.textContent = "複製"
    button.setAttribute("aria-label", code.classList.contains("language-sh") ? "複製指令" : "複製內容")
    wrapper.append(button)
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(code.textContent.trimEnd())
        button.textContent = "已複製"
      } catch {
        const range = document.createRange()
        range.selectNodeContents(code)
        const selection = window.getSelection()
        selection.removeAllRanges()
        selection.addRange(range)
        button.textContent = "請手動複製"
      }
      setTimeout(() => { button.textContent = "複製" }, 2000)
    })
  }
  const menu = document.querySelector("aside details")
  if (!menu) return
  const narrow = matchMedia("(max-width: 850px)")
  function sizeMenu() { menu.open = !narrow.matches }
  sizeMenu()
  narrow.addEventListener("change", sizeMenu)
  const links = [...menu.querySelectorAll("a")]
  for (const link of links) link.addEventListener("click", () => {
    if (narrow.matches) menu.open = false
  })
  const sections = links.map(link => document.getElementById(link.hash.slice(1)))
  function highlight() {
    const active = sections.findLastIndex(section => section.getBoundingClientRect().top <= 125)
    links.forEach((link, i) => {
      if (i === active) link.setAttribute("aria-current", "location")
      else link.removeAttribute("aria-current")
    })
  }
  highlight()
  window.addEventListener("scroll", highlight, {passive:true})
})()

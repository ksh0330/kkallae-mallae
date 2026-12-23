// v-reveal="기다릴 시간(ms)": 처음 화면에 들어올 때 한 번 올라온다.
// 움직임 줄이기를 켰거나 지원하지 않는 브라우저에서는 아무것도 숨기지 않는다.
let observer

function show(entries) {
  for (const { target, isIntersecting } of entries) {
    if (!isIntersecting) continue
    target.classList.add('reveal--in')
    observer.unobserve(target)
  }
}

export const vReveal = {
  mounted(element, { value }) {
    if (!('IntersectionObserver' in window) || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    observer ??= new IntersectionObserver(show, { rootMargin: '0px 0px -12% 0px' })
    element.style.setProperty('--reveal-delay', `${value || 0}ms`)
    element.classList.add('reveal')
    observer.observe(element)
  },
  unmounted(element) {
    observer?.unobserve(element)
  },
}

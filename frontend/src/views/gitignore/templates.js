export const CATEGORIES = [
  { value: 'os', label: '운영체제' },
  { value: 'agent', label: 'AI 에이전트' },
  { value: 'language', label: '개발 언어' },
  { value: 'tool', label: '프레임워크와 도구' },
  { value: 'editor', label: '편집기' },
]

const MAX_RESULTS = 24
const plain = (text) => text.toLowerCase().replace(/[\s._-]/g, '')

// 이름과 다른 이름에서 찾는다. 정확히 같은 것, 앞부분이 같은 것, 들어 있는 것 순서로 보여준다.
export function searchTemplates(templates, text) {
  const query = plain(text)
  if (!query) return []
  return templates
    .map((item) => {
      const words = [item.name, item.key, ...item.aliases]
      const rank = (word) => {
        const value = plain(word)
        if (value === query) return 0
        if (value.startsWith(query)) return 1
        return value.includes(query) ? 2 : 3
      }
      const ranks = words.map(rank)
      const best = Math.min(...ranks)
      const match = words[ranks.indexOf(best)]
      // 다른 이름으로 찾았으면 왜 나왔는지 함께 보여준다.
      return { item, best, alias: item.aliases.includes(match) ? match : '' }
    })
    .filter(({ best }) => best < 3)
    .sort((a, b) => a.best - b.best)
    .slice(0, MAX_RESULTS)
}

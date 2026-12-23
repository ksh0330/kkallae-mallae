// 남은 AI 횟수가 언제 다시 차는지 한 줄로 알린다.
// 서버가 resets_at(한국 시간 0시 초기화)을 주면 그 시각을, 아직 없으면 next_at(쓴 지 24시간 뒤)을 쓴다.
export function refillText(usage, now = new Date()) {
  if (usage?.resets_at) return `오늘 밤 12시에 ${usage.limit}회로 초기화돼요`
  if (!usage?.next_at) return ''
  const next = new Date(usage.next_at)
  const day = next.toDateString() === now.toDateString() ? '오늘' : '내일'
  return `${day} ${next.toLocaleTimeString('ko-KR', { hour: 'numeric', minute: '2-digit' })}부터 다시 채워져요`
}

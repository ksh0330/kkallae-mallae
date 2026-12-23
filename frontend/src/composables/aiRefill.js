// AI 횟수가 언제 다시 차는지 한 줄로 알린다. 서버가 매일 한국 시간 0시에 초기화한다.
export const refillText = (usage) => (usage?.resets_at ? `오늘 밤 12시에 ${usage.limit}회로 초기화됩니다` : '')

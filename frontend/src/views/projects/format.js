const dateTime = new Intl.DateTimeFormat('ko-KR', { dateStyle: 'medium', timeStyle: 'short' })

export const formatDateTime = (value) => dateTime.format(new Date(value))

// 글과 댓글의 ``` 사이를 코드 블록으로 나눈다. HTML은 만들지 않고 글자만 돌려준다.
// 닫지 않은 ```는 적은 그대로 둔다.
const FENCE = /^[ \t]*```[ \t]*([\w+#.-]*)[ \t]*\n([\s\S]*?)^[ \t]*```[ \t]*$/gm

export function bodyParts(body) {
  const source = body.replace(/\r\n?/g, '\n')
  const parts = []
  let at = 0
  const addText = (end) => {
    const text = source.slice(at, end).replace(/^\n+|\n+$/g, '')
    if (text) parts.push({ text })
  }
  for (const match of source.matchAll(FENCE)) {
    addText(match.index)
    parts.push({ code: match[2].replace(/\n$/, ''), language: match[1] })
    at = match.index + match[0].length
  }
  addText(source.length)
  return parts
}

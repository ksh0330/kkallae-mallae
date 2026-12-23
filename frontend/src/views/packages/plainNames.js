// 영어 설명만으로는 무엇인지 알기 어려운 패키지의 한국어 한 줄 설명. 많이 쓰는 것과 시연에 나오는 것만 적는다.
// PyPI의 설명을 바탕으로 직접 쓴 글이며 판정에는 쓰지 않는다. 여기 없으면 PyPI의 원문을 보여준다.
// 서버의 한국어 검색도 같은 파일을 읽는다. 설명은 그 파일에서만 바꾼다.
import PLAIN from '../../../../backend/packages/plain_names.json'

export const plainSummary = (name) => (Object.hasOwn(PLAIN, name) ? PLAIN[name] : '')

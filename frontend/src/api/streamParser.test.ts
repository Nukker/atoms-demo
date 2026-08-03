import { describe, expect, it } from 'vitest'
import {
  HTML_MARK,
  StreamParser,
  SUGGESTIONS_MARK,
  THINKING_MARK,
  parseComplete,
  splitSuggestions,
} from './streamParser'

const HTML_DOC = '<!DOCTYPE html><html><body><h1>Hi</h1></body></html>'

function fullOutput() {
  return (
    `${THINKING_MARK}\n我先规划一下。\n` +
    `${HTML_MARK}\n${HTML_DOC}\n` +
    `${SUGGESTIONS_MARK}\n城市搜索 | 定位 | 天气图标\n`
  )
}

describe('parseComplete', () => {
  it('parses all three sections', () => {
    const r = parseComplete(fullOutput())
    expect(r.thinking).toBe('我先规划一下。')
    expect(r.html).toBe(HTML_DOC)
    expect(r.suggestions).toEqual(['城市搜索', '定位', '天气图标'])
  })

  it('does not truncate on the HTML doc closing tags', () => {
    const r = parseComplete(fullOutput())
    expect(r.html.endsWith('</html>')).toBe(true)
  })

  it('handles missing suggestions', () => {
    const r = parseComplete(`${THINKING_MARK}\nplan\n${HTML_MARK}\n${HTML_DOC}`)
    expect(r.html).toBe(HTML_DOC)
    expect(r.suggestions).toEqual([])
  })

  it('degrades when no marks but doctype present', () => {
    const r = parseComplete(`I thought about it. ${HTML_DOC}`)
    expect(r.html.startsWith('<!DOCTYPE html')).toBe(true)
    expect(r.thinking).toContain('I thought about it.')
  })

  it('treats mark-less non-html text as thinking', () => {
    const r = parseComplete('抱歉，需要更多信息。')
    expect(r.html).toBe('')
    expect(r.thinking).toContain('抱歉')
  })
})

describe('StreamParser incremental', () => {
  it('accumulates correctly across many small chunks', () => {
    const full = fullOutput()
    const parser = new StreamParser()
    // Feed one character at a time to stress the partial-marker handling.
    for (const ch of full) parser.push(ch)
    parser.finalize()
    const r = parser.result()
    expect(r.thinking).toBe('我先规划一下。')
    expect(r.html).toBe(HTML_DOC)
    expect(r.suggestions).toEqual(['城市搜索', '定位', '天气图标'])
  })

  it('never leaks a sentinel into the HTML when split mid-marker', () => {
    const full = fullOutput()
    const parser = new StreamParser()
    // Split into awkward 7-char chunks that cut markers in half.
    for (let i = 0; i < full.length; i += 7) parser.push(full.slice(i, i + 7))
    parser.finalize()
    const r = parser.result()
    expect(r.html).not.toContain('ATOMS_')
    expect(r.html).toBe(HTML_DOC)
  })

  it('exposes thinking live before html arrives', () => {
    const parser = new StreamParser()
    parser.push(`${THINKING_MARK}\n正在思考`)
    expect(parser.thinking).toContain('正在思考')
    expect(parser.html).toBe('')
  })
})

describe('splitSuggestions', () => {
  it('splits on ascii and fullwidth bars', () => {
    expect(splitSuggestions('a | b ｜ c')).toEqual(['a', 'b', 'c'])
  })
  it('drops empties', () => {
    expect(splitSuggestions(' |  | x |')).toEqual(['x'])
  })
})

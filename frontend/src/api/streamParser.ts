/**
 * Incremental parser for Alex's streamed output.
 *
 * The model emits three sentinel-delimited sections:
 *   ===ATOMS_THINKING===   ... reasoning (streamed to the left panel)
 *   ===ATOMS_HTML===       ... full self-contained HTML document
 *   ===ATOMS_SUGGESTIONS===  chip one | chip two | chip three
 *
 * We feed deltas in as they arrive and expose the accumulated thinking/html/
 * suggestions. Sentinels are namespaced so they never collide with the HTML
 * document's own tags. Includes degradation when sentinels are missing.
 */

export const THINKING_MARK = '===ATOMS_THINKING==='
export const HTML_MARK = '===ATOMS_HTML==='
export const SUGGESTIONS_MARK = '===ATOMS_SUGGESTIONS==='

export type Section = 'preamble' | 'thinking' | 'html' | 'suggestions'

export interface ParseResult {
  thinking: string
  html: string
  suggestions: string[]
}

export function splitSuggestions(raw: string): string[] {
  return raw
    .replace(/｜/g, '|')
    .split('|')
    .map((s) => s.trim())
    .filter(Boolean)
}

export class StreamParser {
  private buffer = ''
  private section: Section = 'preamble'
  thinking = ''
  html = ''
  suggestionsRaw = ''

  /** Feed a delta; returns which sections changed so the UI can react. */
  push(delta: string): void {
    this.buffer += delta
    // Process the buffer looking for section transitions. We keep unconsumed
    // tail in `buffer` only when it might be a partial sentinel.
    this.consume()
  }

  private consume(): void {
    // Loop so multiple markers in one delta are all handled.
    // eslint-disable-next-line no-constant-condition
    while (true) {
      const nextMark = this.findNextMark()
      if (!nextMark) {
        // No complete marker present. Emit everything except a possible
        // partial-marker tail, which we retain in the buffer.
        const safeLen = this.buffer.length - this.maxPartialMarkerLen()
        if (safeLen > 0) {
          this.appendToSection(this.buffer.slice(0, safeLen))
          this.buffer = this.buffer.slice(safeLen)
        }
        return
      }
      // Emit text before the marker into the current section.
      if (nextMark.index > 0) {
        this.appendToSection(this.buffer.slice(0, nextMark.index))
      }
      // Advance past the marker and switch section.
      this.buffer = this.buffer.slice(nextMark.index + nextMark.mark.length)
      this.section = nextMark.section
      // Trim a single leading newline right after a marker for cleanliness.
      if (this.buffer.startsWith('\n')) this.buffer = this.buffer.slice(1)
    }
  }

  private findNextMark(): { index: number; mark: string; section: Section } | null {
    const candidates: { index: number; mark: string; section: Section }[] = []
    const t = this.buffer.indexOf(THINKING_MARK)
    if (t !== -1) candidates.push({ index: t, mark: THINKING_MARK, section: 'thinking' })
    const h = this.buffer.indexOf(HTML_MARK)
    if (h !== -1) candidates.push({ index: h, mark: HTML_MARK, section: 'html' })
    const s = this.buffer.indexOf(SUGGESTIONS_MARK)
    if (s !== -1) candidates.push({ index: s, mark: SUGGESTIONS_MARK, section: 'suggestions' })
    if (candidates.length === 0) return null
    candidates.sort((a, b) => a.index - b.index)
    return candidates[0]
  }

  /** Longest suffix of buffer that could be the start of any marker. */
  private maxPartialMarkerLen(): number {
    const marks = [THINKING_MARK, HTML_MARK, SUGGESTIONS_MARK]
    let max = 0
    for (const mark of marks) {
      const limit = Math.min(mark.length - 1, this.buffer.length)
      for (let k = limit; k > 0; k--) {
        if (this.buffer.endsWith(mark.slice(0, k))) {
          if (k > max) max = k
          break
        }
      }
    }
    return max
  }

  private appendToSection(text: string): void {
    switch (this.section) {
      case 'thinking':
        this.thinking += text
        break
      case 'html':
        this.html += text
        break
      case 'suggestions':
        this.suggestionsRaw += text
        break
      case 'preamble':
        // Text before any marker: treat as thinking (degradation path).
        this.thinking += text
        break
    }
  }

  /** Flush any retained tail (call when the stream ends). */
  finalize(): void {
    if (this.buffer) {
      this.appendToSection(this.buffer)
      this.buffer = ''
    }
  }

  get suggestions(): string[] {
    return splitSuggestions(this.suggestionsRaw)
  }

  result(): ParseResult {
    return {
      thinking: this.thinking.trim(),
      html: this.html.trim(),
      suggestions: this.suggestions,
    }
  }
}

/** One-shot parse of a complete text (used in tests + degradation). */
export function parseComplete(text: string): ParseResult {
  const parser = new StreamParser()
  parser.push(text)
  parser.finalize()
  const res = parser.result()

  // Degradation: no HTML sentinel but the text contains a real HTML document.
  if (!res.html && !text.includes(HTML_MARK)) {
    const match = /<!DOCTYPE html|<html/i.exec(text)
    if (match) {
      let rest = text.slice(match.index)
      let suggestions = res.suggestions
      const sIdx = rest.indexOf(SUGGESTIONS_MARK)
      if (sIdx !== -1) {
        suggestions = splitSuggestions(rest.slice(sIdx + SUGGESTIONS_MARK.length))
        rest = rest.slice(0, sIdx)
      }
      return {
        thinking: text.slice(0, match.index).replace(THINKING_MARK, '').trim(),
        html: rest.trim(),
        suggestions,
      }
    }
  }
  return res
}

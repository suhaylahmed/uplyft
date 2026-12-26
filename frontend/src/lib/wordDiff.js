// Skills lists often have no spaces ("React.js,Angular"), so separators count as their own tokens.
const TOKEN = /\s+|[,|/;()]|[^\s,|/;()]+/g;

function mergeRuns(tokens, isChanged) {
    const runs = [];
    tokens.forEach((text, index) => {
        // A space is part of a change only when the words on both sides changed.
        const changed = text.trim() ? isChanged[index] : Boolean(isChanged[index - 1] && isChanged[index + 1]);
        const last = runs[runs.length - 1];
        if (last && last.changed === changed) last.text += text;
        else runs.push({ text, changed });
    });
    return runs;
}

/** Split two lines into runs of { text, changed }, so each side can mark what differs. */
export function wordDiff(before, after) {
    const a = before.match(TOKEN) ?? [];
    const b = after.match(TOKEN) ?? [];
    const common = Array.from({ length: a.length + 1 }, () => new Array(b.length + 1).fill(0));
    for (let i = a.length - 1; i >= 0; i -= 1) {
        for (let j = b.length - 1; j >= 0; j -= 1) {
            common[i][j] = a[i] === b[j] ? common[i + 1][j + 1] + 1 : Math.max(common[i + 1][j], common[i][j + 1]);
        }
    }

    const removed = a.map(() => true);
    const added = b.map(() => true);
    let i = 0;
    let j = 0;
    while (i < a.length && j < b.length) {
        if (a[i] === b[j]) {
            removed[i] = false;
            added[j] = false;
            i += 1;
            j += 1;
        } else if (common[i + 1][j] >= common[i][j + 1]) i += 1;
        else j += 1;
    }
    return { before: mergeRuns(a, removed), after: mergeRuns(b, added) };
}

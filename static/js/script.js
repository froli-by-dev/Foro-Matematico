
function solveInequality() {
    const a = Number(document.getElementById("a").value);
    const b = Number(document.getElementById("b").value);
    const c = Number(document.getElementById("c").value);

    const operator = document.getElementById("operator").value;
    const result = document.getElementById("result");

    if (
        !Number.isFinite(a) ||
        !Number.isFinite(b) ||
        !Number.isFinite(c) ||
        a === 0
    ) {
        result.textContent =
            "Introduce valores válidos. El coeficiente a no puede ser cero.";
        return;
    }

    if (!["<", ">", "<=", ">="].includes(operator)) {
        result.textContent = "Selecciona una desigualdad válida.";
        return;
    }

    const delta = b * b - 4 * a * c;
    const tolerance = 1e-10;

    let roots = [];

    if (delta > tolerance) {
        roots = [
            (-b - Math.sqrt(delta)) / (2 * a),
            (-b + Math.sqrt(delta)) / (2 * a)
        ].sort((x, y) => x - y);

    } else if (Math.abs(delta) <= tolerance) {
        roots = [-b / (2 * a)];
    }

    function evaluate(x) {
        return a * x * x + b * x + c;
    }

    function satisfies(value) {
        if (operator === ">") return value > tolerance;
        if (operator === "<") return value < -tolerance;
        if (operator === ">=") return value >= -tolerance;
        if (operator === "<=") return value <= tolerance;
    }

    const boundaries = [-Infinity, ...roots, Infinity];
    const intervals = [];

    // Comprobar cada intervalo
    for (let i = 0; i < boundaries.length - 1; i++) {
        const left = boundaries[i];
        const right = boundaries[i + 1];

        let testPoint;

        if (!Number.isFinite(left)) {
            testPoint = right - Math.max(1, Math.abs(right));
        } else if (!Number.isFinite(right)) {
            testPoint = left + Math.max(1, Math.abs(left));
        } else {
            testPoint = left + (right - left) / 2;
        }

        if (satisfies(evaluate(testPoint))) {
            intervals.push([left, right]);
        }
    }

    const inclusive = operator.includes("=");

    const solution = intervals.map(([left, right]) => {
        const leftBracket =
            inclusive && Number.isFinite(left) ? "[" : "(";

        const rightBracket =
            inclusive && Number.isFinite(right) ? "]" : ")";

        return `${leftBracket}${format(left)}, ${format(right)}${rightBracket}`;
    });

    if (solution.length === 0) {
        result.textContent = "No existen soluciones reales.";
        return;
    }

    result.innerHTML = `
        <strong>Conjunto solución:</strong>
        <p>${solution.join(" ∪ ")}</p>
        <small>Discriminante: Δ = ${format(delta)}</small>
    `;
}

function format(number) {
    if (number === Infinity) return "∞";
    if (number === -Infinity) return "-∞";

    return Number(number.toFixed(4)).toString();
}

document.addEventListener('DOMContentLoaded', function() {
    const sections = document.querySelectorAll('.section');

    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(function(entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, observerOptions);

    sections.forEach(function(section) {
        observer.observe(section);
    });
});

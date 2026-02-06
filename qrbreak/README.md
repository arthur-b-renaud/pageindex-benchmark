# QRBreak

**Can you hijack a QR code with just a black pen?**

## The Concept

This project explores a fascinating security question: given a printed QR code that points to a URL, can we redirect it to a *different* URL by adding black dots with a simple pen?

QR codes have error correction built in, but they also have redundancy. The hypothesis is that by strategically placing a minimal number of black marks, we can alter the encoded data to point to an attacker-controlled URL.

## Goals

1. **Minimize modifications** — Find the smallest number of dots/marks needed to successfully reroute a QR code
2. **AI-assisted discovery** — Use machine learning and optimization techniques to find optimal dot placements
3. **Real-world feasibility** — Solutions should be achievable with a basic black pen on a printed QR code

## Methods to Explore

- **Brute force search** — Systematically test dot placements
- **Genetic algorithms** — Evolve optimal modification patterns
- **Gradient-based optimization** — Treat it as a differentiable problem
- **LLM-assisted reasoning** — Use AI to reason about QR structure and suggest placements
- **Reed-Solomon exploitation** — Leverage knowledge of QR error correction

## Use Cases

### Security Research
Demonstrate the vulnerability of printed QR codes in public spaces (menus, posters, payment systems).

### Recruitment Challenge @ Exalt
This project doubles as a hiring challenge! If you can:
- Understand the problem
- Propose a creative solution
- Implement a working proof-of-concept

...we want to talk to you. Reach out to join [Exalt](https://exalt.fr).

## Structure

```
qrbreak/
├── README.md
├── examples/           # Simple worked examples
├── src/                # Core algorithms
├── notebooks/          # Experimentation notebooks
└── results/            # Documented successes
```

## Getting Started

*Coming soon — watch this space for examples and tooling.*

## Disclaimer

This project is for **educational and security research purposes only**. Do not use these techniques maliciously. Always obtain proper authorization before testing on QR codes you do not own.

---

*A project by [Exalt](https://exalt.fr)*

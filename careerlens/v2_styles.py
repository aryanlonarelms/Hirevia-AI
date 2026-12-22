
"""Hirevia AI V2 — visual enhancements."""

V2_CSS = """
<style>

/* Premium animated background */
[data-testid="stAppViewContainer"] {
    background:
      radial-gradient(
        ellipse at 85% 5%,
        rgba(214, 46, 72, 0.13),
        transparent 45%
      ),
      #111014;
}

/* Animated hero */
.hirevia-hero {
    position: relative;
    overflow: hidden;
    background: linear-gradient(
        125deg,
        #20191f 0%,
        #46202e 65%,
        #6f2540 100%
    );
    border: 1px solid #773c50;
    border-radius: 24px;
    box-shadow: 0 20px 55px rgba(0, 0, 0, .3);
    animation: hvReveal .8s ease-out both;
}

.hirevia-hero::before {
    content: "";
    position: absolute;
    width: 240px;
    height: 240px;
    right: -70px;
    top: -90px;
    border-radius: 50%;
    background: rgba(255, 110, 140, .16);
    filter: blur(55px);
    pointer-events: none;
    animation: hvGlow 5s ease-in-out infinite alternate;
}

.hirevia-hero h1 {
    font-size: clamp(2.2rem, 4vw, 3.6rem);
    font-weight: 800;
    letter-spacing: -.045em;
}

/* Animated dashboard cards */
.hirevia-card,
.hirevia-kpi {
    transition:
      transform .25s ease,
      box-shadow .25s ease,
      border-color .25s ease;
}

.hirevia-card:hover,
.hirevia-kpi:hover {
    transform: translateY(-4px);
    border-color: #a83a57;
    box-shadow: 0 12px 35px rgba(0, 0, 0, .28);
}

/* Buttons */
.stButton button {
    transition:
      transform .2s ease,
      box-shadow .2s ease;
}

.stButton button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(214, 46, 72, .22);
}

/* Entrance animations */
@keyframes hvReveal {
    from {
        opacity: 0;
        transform: translateY(18px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes hvGlow {
    from { transform: translate(0, 0); }
    to { transform: translate(-35px, 30px); }
}

/* Accessibility */
@media (prefers-reduced-motion: reduce) {
    .hirevia-hero,
    .hirevia-hero::before {
        animation: none !important;
    }

    .hirevia-card,
    .hirevia-kpi,
    .stButton button {
        transition: none !important;
    }
}

</style>
"""

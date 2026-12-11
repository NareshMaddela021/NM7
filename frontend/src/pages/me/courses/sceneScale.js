// nm7 Courses: the scale a scene is drawn at. In full screen (LessonFullV2.jsx) every scene is scaled with a CSS
// transform to fit its box, so screen distances (getBoundingClientRect, pointer clientX / clientY) are that many times
// the scene's own pixels. Code that draws or measures inside a scene divides screen distances by this scale. Anywhere
// else it is 1 (nothing changes).

/** The transform scale of `el` inside a full screen scene (`[data-fs2-scale]`), else 1. */
export function scaleOf(el) {
  if (!el?.closest?.('[data-fs2-scale]') || !el.offsetWidth) return 1;
  return el.getBoundingClientRect().width / el.offsetWidth || 1;
}

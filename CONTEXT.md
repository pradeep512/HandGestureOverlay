# HandGestureOverlay

A Windows screen-overlay application that lets the user control the mouse and issue commands through webcam-tracked hand gestures.

## Language

**Cursor Hand**:
The hand that drives the pointer: movement, clicks, scroll, pinch-grab drag & drop, zoom. Right hand by default (configurable). Fully functional even when it is the only hand visible.
_Avoid_: Dominant hand, mouse hand, primary hand

**Command Hand**:
The hand that issues discrete commands: back/forward navigation, screenshots, clipboard operations, and the Tracking Toggle. Left hand by default.
_Avoid_: Secondary hand, off hand

**Active**:
The state in which recognized gestures inject real input.
_Avoid_: On, enabled, running

**Standby**:
The state in which hand tracking continues (at reduced frame rate) but nothing is injected. The only gesture recognized is the Tracking Toggle.
_Avoid_: Off, paused, disabled

**Tracking Toggle**:
Switching between Active and Standby via a Held Pose: the Command Hand's pinky extended with all other fingers curled. Backed up by a global hotkey and the tray icon. Works one-handed.
_Avoid_: Pause, mute, wrist tap (rejected: requires hand overlap, where tracking is weakest)

**Grace Period**:
The ~1 second after any Tracking Toggle during which poses must return to neutral before gestures arm, so the toggling motion itself cannot fire a gesture.
_Avoid_: Cooldown (reserved for repeat-suppression on Nav Swipes)

**Pinch**:
Thumb–index closure on the Cursor Hand, acting exactly as the left mouse button: closed = button down, open = button up. Click, double-click, drag & drop, and selection all derive from it.
_Avoid_: Grab, tap, click gesture

**Right Pinch**:
Thumb–middle-finger closure on the Cursor Hand, acting as the right mouse button.

**Scroll Pose**:
Index and middle fingers extended together on the Cursor Hand; vertical hand movement scrolls while the cursor stays frozen.
_Avoid_: Two-finger mode

**Nav Swipe**:
An open-palm horizontal swipe of the Command Hand: toward screen-left = Back, toward screen-right = Forward, injected as mouse buttons X1/X2. Requires minimum velocity, an open-palm pose to arm, and a cooldown between fires.
_Avoid_: Wave, flick

**Held Pose**:
The Command Hand's pattern for discrete commands: a static pose sustained for about half a second fires once. Static by design so it can fire while the Cursor Hand is mid-task without disturbing it.
_Avoid_: Long press

**Screenshot Hold**:
Held Pose: the Command Hand's pinch, injecting Win+PrtScn (native full-screen capture to Pictures\Screenshots).

**Copy Hold**:
Held Pose: closed fist ("grab it"), injecting Ctrl+C.

**Cut Hold**:
Held Pose: index and middle fingers extended like scissors, injecting Ctrl+X.

**Paste Hold**:
Held Pose: thumbs-up ("drop it here"), injecting Ctrl+V.

**Zoom Gesture**:
Both hands pinching simultaneously and moving apart or together, injected as Ctrl+scroll. Only works in applications that honor Ctrl+scroll zoom.

**Active Region**:
The sub-rectangle of the camera frame that maps absolutely onto the screen. Smaller than the full frame so the cursor reaches screen edges without the hand straining to the camera's field-of-view limits.
_Avoid_: Frame, bounding box, control area

**Edge Hop**:
Moving the cursor to the neighboring monitor by holding it against the shared screen edge for a short dwell (~300ms). The Active Region maps to one monitor at a time at full precision; the Edge Hop is the only way to cross monitors. Works mid-drag.
_Avoid_: Monitor switch, teleport

**Cursor Freeze**:
Briefly pinning the cursor in place while a pinch or click gesture is forming, so finger movement during the gesture doesn't drag the cursor off target.
_Avoid_: Click stabilization, lock

**Mirror Mode**:
The coordinate convention where hand movement maps to the screen as in a mirror — moving the physical hand toward the user's left moves the cursor left on screen. Always on.

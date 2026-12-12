# Reading the six poses

In each 24 × 24 RGBA frame, a brass pixel (`#fcdb91`) sits on the body and an orange pixel (`#ff735c`) marks the nose. A nose to the right of the brass pixel means the robot faces right. The near toe is teal (`#71d9ca`) and the far toe is blue (`#9aa8f5`). Each landmark occurs once, fully opaque.

Row 21 is the floor, counting from zero at the top. One toe is on that row while the other swings. Read the swinging toe's horizontal offset from the brass pixel along the facing direction. Positive means in front of the body.

| Phase | Planted toe | Swing offset (px) | Swing height above floor (px) |
| --- | --- | ---: | ---: |
| 0 | Near | −2 | 1 |
| 1 | Near | 0 | 3 |
| 2 | Near | +2 | 1 |
| 3 | Far | −2 | 1 |
| 4 | Far | 0 | 3 |
| 5 | Far | +2 | 1 |

Playback must advance one phase per frame, including 5 back to 0. Both sides may start on any common phase. For each adjacent pair with the same toe planted, add the movement of the frame on the ground (+1 px going right, −1 px going left) to the toe's change in column. The magnitude is the slide in pixels. When the planted toe changes, a new contact starts.

| Group | Expected result |
| --- | --- |
| `steady` | Both loops advance normally. Left and right match under reflection at every index. Every measured contact stays put. |
| `reversed` | Left poses play 0, 5, 4, 3, 2, 1. All six face left. Six transitions run backwards, four planted contacts slide 2 px, and four frames differ from the expected mirror. |
| `slide` | The near toe is displaced by 2 px at phase 1 on both sides. Each side reports 2 px entering and leaving that frame. Facing, order and mirror all pass. |

On the steady right step, the near toe has local columns 12, 11, 10. Add frame origins 0, 1, 2 and its ground columns are 12, 12, 12. On the sliding step the local columns are 12, 13, 10 and the ground columns become 12, 14, 12. The two findings measure one misplaced pose on either side of its peak.

# Drishti • 90-second pitch

Open the built-in demo before speaking. Press P. Start from the first frame. Keep the SYNTHETIC badge visible.

**0–16 seconds • Review**  
“A student steps out from behind a stopped bus. A rider and a pedestrian may both be looking, yet neither can see the other. Can one fixed camera tell us when that obstruction matters, and help us redesign the stop?”

**16–32 seconds • Pause on WARN**  
“The amber line crosses the bus. The rider’s arrival also overlaps the pedestrian’s predicted time in the lane. Both checks trigger the simulated sign. When tracking fails, we withhold the decision. No alert makes no promise about crossing conditions.”

**32–47 seconds • Test a new stop**  
“Now keep the same paths and move only the bus. Watch the line open earlier. The two views compare the current stop and a proposed position. These are modelled visibility times, not stopping distances.”

**47–62 seconds • Move the slider**  
“More visibility can mean a longer walk. Moving a stop could also change where people cross. An engineer would need to check accessibility, queues and actual behaviour before recommending a change.”

**62–76 seconds • Evidence**  
“We compared both rules on the same synthetic encounters. In this run Drishti reduced false alarms, but it missed more hidden conflicts. The darkness scenario is a stress test of noise and missing tracks.”

**76–90 seconds • Limitations**  
“Our next step near KIET is an authorised observation study. We need a measured crossing, independent reviewers and unseen test days. We would first log decisions privately, with no public sign.”

## Questions worth preparing for

- **Where is the real evidence?** Two existing uncalibrated recordings exercised decoding, inference and tracking. Neither validates a warning. Show RESULTS.md. No KIET camera study has been completed.
- **What is the accuracy?** No independently labelled test set exists. Report missed hidden conflicts, false alarms per hour and lead time with uncertainty. Detector quality requires separate box labels.
- **Why is the moving example different from the deck?** The deck holds a pedestrian at the kerb. Here the pedestrian moves and visibility is sampled at frame timestamps. The deck formula is a test oracle for one geometry.
- **What if the camera cannot see behind the bus?** It needs a different viewpoint from the rider. If either approach is obscured, relocate the camera or decline the trial. No algorithm can recover a never-observed person reliably here.
- **How is privacy handled?** Use permitted, previously de-identified recordings. The working preview is readable. Delete dashboard data after showing it. Blur is a presentation aid. The original and exports remain under the operator’s control.
- **What is new?** One set of time-aligned paths supports both a simulated warning and a stop-placement comparison. No claim of a first invention, proven crash reduction or approval for field deployment.

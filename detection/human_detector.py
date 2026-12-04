"""Human detector: pose model + ByteTrack in one call (spec D10).
Returns PersonDetection records in original-frame pixels."""
from ultralytics import YOLO

from config.settings import Settings
from core.schemas import FrameContext, Keypoint, PersonDetection


def results_to_detections(boxes_xyxy, confs, ids, kpts, frame_idx, t, scale):
    """Convert model output (processing-image pixels) to PersonDetection records
    in original-frame pixels. ids may be None. kpts has shape (N, 17, 3)."""
    out = []
    for i in range(len(boxes_xyxy)):
        x1, y1, x2, y2 = (float(v) / scale for v in boxes_xyxy[i])
        keypoints = [Keypoint(float(k[0]) / scale, float(k[1]) / scale, float(k[2]))
                     for k in kpts[i]]
        track_id = None if ids is None else int(ids[i])
        out.append(PersonDetection(
            frame_idx=frame_idx, t=t, track_id=track_id,
            box=(x1, y1, x2, y2), confidence=float(confs[i]), keypoints=keypoints))
    return out


class HumanDetector:
    """Use one instance per job: tracker state persists inside the model."""

    def __init__(self, settings: Settings = None):
        self.settings = settings or Settings()
        self.model = YOLO(self.settings.pose_model_path)

    def detect(self, frame: FrameContext):
        s = self.settings
        r = self.model.track(frame.image, persist=True, tracker=s.tracker,
                             imgsz=s.pose_imgsz, conf=s.pose_conf, verbose=False)[0]
        if r.boxes is None or len(r.boxes) == 0 or r.keypoints is None:
            return []
        ids = r.boxes.id.cpu().numpy() if r.boxes.id is not None else None
        return results_to_detections(
            r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy(), ids,
            r.keypoints.data.cpu().numpy(), frame.idx, frame.t, frame.scale)

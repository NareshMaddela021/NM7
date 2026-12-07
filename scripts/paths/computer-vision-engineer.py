# Generator for the Computer Vision Engineer learning path: writes
# frontend/src/content/roadmaps/computer-vision-engineer.json and frontend/src/content/quizzes/computer-vision-engineer.json.
# Run: python3 scripts/paths/computer-vision-engineer.py
import json
import os
import re

RID = "computer-vision-engineer"
HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, "..", "..", "frontend", "src", "content")


def sl(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40].strip("-")


def yt(name, handle, lang="English"):
    return {"kind": "youtube", "title": name, "channel": name, "url": f"https://www.youtube.com/@{handle}", "lang": lang}


def web(title, url, note=""):
    return {"kind": "web", "title": title, "url": url, **({"note": note} if note else {})}


def nm7(title, to, note=""):
    return {"kind": "nm7", "title": title, "url": to, **({"note": note} if note else {})}


def groups(n, core, adv):
    return [{"label": lab, "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in ts]} for lab, ts in (("Core", core), ("Advanced", adv))]


def step(n, title, time, core, adv, pro, avoid, edge, res, milestone="", note=""):
    return {"n": n, "title": title, "time": time, "groups": groups(n, core, adv),
            "tips": {"pro": pro, "avoid": avoid, "edge": edge}, "resources": res,
            "id": f"s{n}", "milestone": milestone, "note": note}


def Q(level, q, opts, why, code="", lang=""):
    """opts[0] is the right answer; the builder moves it to a spread-out slot."""
    return {"level": level, "q": q, "opts": opts, "why": why, "code": code, "lang": lang}


PAT = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2]


def build_quiz(qs_by_step):
    steps = {}
    for sid, (key, qs, tasks) in qs_by_step.items():
        n = int(sid[1:])
        out = []
        for i, q in enumerate(qs):
            pos = PAT[(i + n) % len(PAT)]
            right, rest = q["opts"][0], q["opts"][1:]
            options = rest[:pos] + [right] + rest[pos:]
            out.append({"id": f"{key}-{i + 1}", "level": q["level"], "q": q["q"], "code": q["code"],
                        "options": options, "answer": pos, "why": q["why"]})
        steps[sid] = {"key": key, "questions": out, "tasks": tasks}
    return {"passPct": 70, "steps": steps}


PYDOC = web("Python tutorial (official docs)", "https://docs.python.org/3/tutorial/")
NUMPY = web("NumPy: the absolute basics", "https://numpy.org/doc/stable/user/absolute_beginners.html")
OCV = web("OpenCV tutorials (official docs)", "https://docs.opencv.org/4.x/d9/df8/tutorial_root.html")
OCVH = web("OpenCV (official site)", "https://opencv.org/")
CS231N = web("Stanford CS231n: Deep Learning for Computer Vision", "https://cs231n.stanford.edu/")
TORCH = web("PyTorch tutorials", "https://pytorch.org/tutorials/")
TV = web("torchvision documentation", "https://pytorch.org/vision/stable/index.html")
HFCV = web("Hugging Face Computer Vision Course", "https://huggingface.co/learn/computer-vision-course")
ULTRA = web("Ultralytics YOLO documentation", "https://docs.ultralytics.com/")
RFBLOG = web("Roboflow blog (practical computer vision guides)", "https://blog.roboflow.com/")
CVAT = web("CVAT documentation", "https://docs.cvat.ai/")
LS = web("Label Studio", "https://labelstud.io/")
COCO = web("COCO dataset and format", "https://cocodataset.org/")
NPTEL = web("NPTEL (free IIT courses, search Deep Learning for Computer Vision)", "https://nptel.ac.in/")
D2L = web("Dive into Deep Learning (free book)", "https://d2l.ai/")
ORT = web("ONNX Runtime", "https://onnxruntime.ai/")
OVINO = web("OpenVINO documentation", "https://docs.openvino.ai/")
TRT = web("NVIDIA TensorRT", "https://developer.nvidia.com/tensorrt")
JETSON = web("NVIDIA Jetson (edge AI)", "https://developer.nvidia.com/embedded-computing")
DLI = web("NVIDIA Deep Learning Institute", "https://www.nvidia.com/en-us/training/")
MP = web("MediaPipe solutions guide", "https://ai.google.dev/edge/mediapipe/solutions/guide")
KHAN_LA = web("Linear algebra (Khan Academy)", "https://www.khanacademy.org/math/linear-algebra")
YT_3B = yt("3Blue1Brown", "3blue1brown")
YT_FCC = yt("freeCodeCamp", "freecodecamp")
YT_CS = yt("Corey Schafer", "coreyms")
YT_CWH = yt("CodeWithHarry", "CodeWithHarry", "Hindi")
YT_KAR = yt("Andrej Karpathy", "AndrejKarpathy")
YT_CX = yt("CampusX", "campusx-official", "Hindi")
YT_KN = yt("Krish Naik", "krishnaik06")
YT_NR = yt("Nicholas Renotte", "NicholasRenotte")

S = [
    step(1, "Python, NumPy and image basics", "4 weeks",
         ["Python essentials", "NumPy arrays and slicing", "Pixels, channels and colour images",
          "Reading and saving images (OpenCV, Pillow)", "Image shapes (height, width, channels)",
          "Data types (uint8 vs float)", "Showing images with Matplotlib", "Git and GitHub"],
         ["Vectorised image operations", "Working with large image folders", "Video files as frames", "Jupyter and VS Code workflows"],
         ["Print shape and dtype of every image while you learn; most bugs show up there.",
          "Remember OpenCV loads BGR; convert to RGB before showing with Matplotlib."],
         ["Looping over pixels in Python when one NumPy line does it.", "Adding uint8 images without thinking about overflow."],
         ["Memory-mapped arrays for huge datasets", "Reading images in parallel with multiprocessing"],
         [PYDOC, NUMPY, OCV, YT_CS, YT_CWH]),
    step(2, "Maths for computer vision", "3 weeks",
         ["Vectors and matrices", "Convolution", "Image gradients", "Linear transformations (rotate, scale, shear)",
          "Homogeneous coordinates", "Probability basics", "Gradient descent"],
         ["Fourier transform basics", "Eigenvalues and PCA", "Least squares fitting", "Camera projection maths"],
         ["Write convolution yourself in NumPy once; filters and CNNs then make sense.",
          "Draw transformations on graph paper before coding them."],
         ["Skipping maths entirely and treating every model as a black box.", "Spending months on theory before writing any code."],
         ["Projective geometry for multi-view vision", "Optimisation tricks used in training"],
         [YT_3B, KHAN_LA, CS231N]),
    step(3, "Classical computer vision with OpenCV", "4 weeks",
         ["Colour spaces (BGR, RGB, HSV, grayscale)", "Resizing and cropping", "Blurring and filtering",
          "Thresholding (Otsu, adaptive)", "Edge detection (Canny)", "Morphology (erode, dilate)",
          "Contours and shapes", "Histograms and equalisation"],
         ["Feature detection (ORB, SIFT)", "Feature matching and homography", "Hough transforms", "Template matching",
          "Background subtraction"],
         ["Try classical methods first for simple, controlled scenes; they are fast and need no training data.",
          "Build small tools with trackbars to tune thresholds live."],
         ["Training a deep model for something a threshold and contours can solve.", "Hard-coding thresholds that break when lighting changes."],
         ["CLAHE for low-light images", "Image stitching for panoramas"],
         [OCV, OCVH, YT_FCC, YT_NR],
         milestone="Image Processing intern, Computer Vision intern"),
    step(4, "Deep learning for images with PyTorch", "5 weeks",
         ["Neural network basics", "PyTorch tensors and training loop", "Convolution and pooling layers",
          "CNN architectures (ResNet, EfficientNet)", "Image classification", "Transfer learning", "Data augmentation",
          "Batch normalisation"],
         ["Vision Transformers (ViT)", "Learning rate schedules", "Class imbalance", "Grad-CAM explanations",
          "Self-supervised features (DINO)"],
         ["Start from a pretrained model; training from scratch is rarely needed.",
          "Look at your augmented images before training with them."],
         ["Augmentations that change the label, like flipping text.", "Judging a model by accuracy alone on imbalanced classes."],
         ["Mixed precision training on small GPUs", "Knowledge distillation into a mobile model"],
         [CS231N, TORCH, TV, D2L, YT_KAR, YT_CX]),
    step(5, "Object detection and segmentation", "5 weeks",
         ["Bounding boxes and IoU", "Non-maximum suppression (NMS)", "One-stage detectors (YOLO)",
          "Two-stage detectors (Faster R-CNN)", "mAP evaluation", "Semantic segmentation (U-Net)",
          "Instance segmentation (Mask R-CNN)", "Training YOLO on a custom dataset"],
         ["Segment Anything (SAM)", "Open-vocabulary detection", "Keypoint and pose estimation",
          "Small object detection", "Detection transformers (DETR)"],
         ["Label a small set well, train, look at the errors, then label more of what fails.",
          "Report mAP per class, not just one number."],
         ["Comparing models evaluated at different IoU thresholds.", "Training on images much smaller than the objects need."],
         ["Tiling large images to find small objects", "Using SAM to speed up mask labelling"],
         [ULTRA, HFCV, RFBLOG, TV, YT_NR],
         milestone="Junior Computer Vision Engineer"),
    step(6, "Video, tracking and 3D vision", "4 weeks",
         ["Reading video streams (RTSP, webcam)", "Optical flow", "Object tracking (SORT, ByteTrack)",
          "Counting and line crossing", "OCR (Tesseract, PaddleOCR)", "Camera calibration"],
         ["Stereo vision and depth", "Monocular depth estimation", "Multi-camera setups", "Action recognition",
          "3D point cloud basics"],
         ["Test on real camera footage early: angles, night and rain change everything.",
          "Skip frames smartly; you rarely need every frame of a 30 FPS stream."],
         ["Counting objects without tracking, so each one is counted many times.", "Ignoring lens distortion in measurement tasks."],
         ["Re-identification across cameras", "Pose estimation with MediaPipe"],
         [OCV, MP, ULTRA, YT_FCC]),
    step(7, "Data, labelling and evaluation", "3 weeks",
         ["Collecting images", "Annotation tools (CVAT, Label Studio)", "Annotation formats (COCO, YOLO, Pascal VOC)",
          "Labelling guidelines and quality checks", "Train, validation and test splits for images",
          "Confusion matrix and error analysis"],
         ["Active learning", "Synthetic data", "Dataset versioning", "Privacy: faces and number plates"],
         ["Write labelling guidelines with picture examples before anyone labels.",
          "Split by video, camera or place, not by random frame."],
         ["Near-duplicate frames in both train and test.", "Publishing images of people or vehicles without blurring faces and plates."],
         ["Label noise detection", "Balancing data across day, night and weather"],
         [CVAT, LS, COCO, RFBLOG]),
    step(8, "Deployment, edge and vision-language models", "4 weeks",
         ["Exporting to ONNX", "Inference speed (FPS and latency)", "Quantisation (FP16, INT8)",
          "TensorRT and OpenVINO", "Edge devices (Jetson, Raspberry Pi)", "Serving a vision API", "Real-time pipelines"],
         ["Multi-stream video with DeepStream", "CLIP and vision-language models", "Monitoring models on cameras",
          "Cloud vision APIs (when to use them)"],
         ["Measure the whole pipeline: decode, preprocess, model and post-process.",
          "Preprocess in production exactly as in training."],
         ["Benchmarking only the model and ignoring video decoding.", "Shipping INT8 models without checking accuracy."],
         ["Zero-shot detection with text prompts", "Running models on phones"],
         [ORT, OVINO, TRT, JETSON, DLI],
         milestone="Computer Vision Engineer"),
]

projects = [
    {"id": "s9-helmet-detector", "title": "Helmet detector",
     "brief": "Label and train a YOLO model to detect two-wheeler riders with and without helmets on Indian road footage; report mAP and failure cases."},
    {"id": "s9-document-scanner-and-ocr", "title": "Document scanner and OCR",
     "brief": "Find a bill's page edges, warp it flat with a homography, clean it with thresholding and read the total and GSTIN with OCR."},
    {"id": "s9-vehicle-counter-on-video", "title": "Vehicle counter on video",
     "brief": "Detect and track vehicles in a traffic video, count them crossing a line by type and direction, and output counts per minute."},
    {"id": "s9-edge-classifier", "title": "Edge classifier",
     "brief": "A crop leaf disease classifier exported to ONNX, quantised, and running on a Raspberry Pi, Jetson or phone with an FPS and accuracy report."},
]
S.append({"n": 9, "title": "Projects", "time": "6-8 weeks", "milestone": "Computer Vision Engineer (junior), AI/ML Engineer",
          "note": "A project ticks only when you add its GitHub link and a demo video or live demo link.",
          "demoLabel": "Demo video or live demo link", "projects": projects,
          "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in projects]}],
          "tips": {"pro": ["Show results on real footage in a demo video, including where the model fails.",
                           "README: problem, data and labelling, model, metrics, speed and how to run it."],
                   "avoid": ["Only showing the best-looking frames.", "Using a public dataset without saying so."],
                   "edge": ["A side-by-side video of FP32 vs INT8 speed", "A small labelled dataset you publish with a clear licence"]},
          "resources": [web("Hugging Face Spaces (free demo hosting)", "https://huggingface.co/spaces"), ULTRA], "id": "s9"})
S.append({"n": 10, "title": "Interview preparation on Nm7", "time": "2-3 weeks",
          "framework": "Problem -> Data -> Model -> Metrics -> Speed -> Deployment",
          "groups": [{"label": "Rounds", "topics": [{"id": f"s10-{sl(t)}", "title": t} for t in [
              "Python and NumPy coding", "Image processing and OpenCV", "Deep learning and CNNs",
              "Detection, segmentation and metrics", "Vision system design (cameras, edge, scale)",
              "Explaining your own projects"]]}],
          "tips": {"pro": ["Be ready to write IoU, NMS or a convolution in NumPy on the spot.",
                           "In design rounds, ask about cameras, lighting, speed and hardware before choosing a model."],
                   "avoid": ["Quoting accuracy without the dataset and metric behind it.", "Saying 'use YOLO' for every problem without trade-offs."],
                   "edge": ["Designing a 50-camera system on a fixed budget", "Explaining how you handled a domain gap at a new site"]},
          "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                        nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
          "id": "s10", "milestone": "", "note": ""})

QUIZ = {
    "s1": ("vis-img", [
        Q("easy", "What does this print (height, then width)?", ["480 640", "640 480", "3 640", "480 3"], "NumPy image shape is (height, width, channels).", code="import numpy as np\nimg = np.zeros((480, 640, 3), dtype=np.uint8)\nprint(img.shape[0], img.shape[1])", lang="py"),
        Q("hard", "What does this print?", ["4", "260", "255", "Error"], "uint8 wraps around: 260 - 256 = 4.", code="import numpy as np\na = np.array([250], dtype=np.uint8)\nprint((a + 10)[0])", lang="py"),
        Q("medium", "What does this print?", ["255", "4", "260", "10"], "cv2.add saturates at 255 instead of wrapping.", code="import numpy as np, cv2\na = np.array([[250]], dtype=np.uint8)\nb = np.array([[10]], dtype=np.uint8)\nprint(cv2.add(a, b)[0, 0])", lang="py"),
        Q("easy", "In which channel order does cv2.imread load a colour image?", ["BGR", "RGB", "HSV", "CMYK"], "Convert with cv2.cvtColor before showing in Matplotlib."),
        Q("easy", "What does this print?", ["(2, 3)", "(3, 2)", "(2, 5)", "(6, 6)"], "Rows 1 to 2 and columns 2 to 4.", code="import numpy as np\nimg = np.arange(36).reshape(6, 6)\nprint(img[1:3, 2:5].shape)", lang="py"),
        Q("medium", "What does this print?", ["[0, 0, 255]", "[255, 0, 0]", "[0, 255, 0]", "[255, 255, 255]"], "A pure blue pixel in BGR becomes [0, 0, 255] in RGB.", code="import numpy as np, cv2\npx = np.array([[[255, 0, 0]]], dtype=np.uint8)\nprint(cv2.cvtColor(px, cv2.COLOR_BGR2RGB)[0, 0].tolist())", lang="py"),
        Q("medium", "About how much memory does one 1920 x 1080 RGB image take as uint8?", ["About 6.2 MB", "About 2 MB", "About 62 MB", "About 620 KB"], "1920 x 1080 x 3 bytes = 6,220,800 bytes."),
        Q("easy", "A uint8 pixel value can range from…", ["0 to 255", "0 to 1", "-128 to 127", "0 to 1024"], "8 bits give 256 values."),
        Q("medium", "What does this print?", ["[[0.0, 0.5, 1.0]]", "[[0, 128, 255]]", "[[0.0, 0.0, 1.0]]", "[[0.0, 1.0, 1.0]]"], "Divide by 255 to scale into 0 to 1.", code="import numpy as np\nimg = np.array([[0, 128, 255]], dtype=np.uint8)\nx = img.astype(np.float32) / 255\nprint(x.round(2).tolist())", lang="py"),
        Q("hard", "PyTorch models expect channels first. What does this print?", ["(3, 224, 224)", "(224, 224, 3)", "(224, 3, 224)", "(3, 3, 224)"], "transpose moves axis 2 (channels) to the front.", code="import numpy as np\nimg = np.zeros((224, 224, 3))\nprint(np.transpose(img, (2, 0, 1)).shape)", lang="py"),
    ], ["Load 20 photos with OpenCV, print their shapes and dtypes, convert them to grayscale and HSV, and save a grid of results with Matplotlib (convert BGR to RGB first).",
        "Extract every 10th frame from a short phone video into a folder and count the frames."]),
    "s2": ("vis-math", [
        Q("easy", "Convolution on an image…", ["slides a small kernel over the image and computes a weighted sum at each position", "sorts pixels by brightness", "changes the file format", "counts the colours"], "Blur, sharpen and edge filters are all convolutions."),
        Q("medium", "What does this print?", ["[3, 5]", "[1, 3, 5, 3]", "[2, 4]", "[6]"], "Valid mode keeps only full overlaps: 1+2 and 2+3.", code="import numpy as np\nprint(np.convolve([1, 2, 3], [1, 1], mode=\"valid\").tolist())", lang="py"),
        Q("medium", "What does this print?", ["5.0", "45.0", "1.0", "9.0"], "A 3x3 mean filter averages the 9 values.", code="import numpy as np\npatch = np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]])\nkernel = np.ones((3, 3)) / 9\nprint(round((patch * kernel).sum(), 2))", lang="py"),
        Q("easy", "An image gradient is large where…", ["brightness changes quickly, like at edges", "the image is all one colour", "the file is large", "the image is in colour"], "Edge detectors look for large gradients."),
        Q("medium", "What does this print?", ["[0, 1]", "[1, 0]", "[-1, 0]", "[0, -1]"], "Rotating (1, 0) by 90 degrees anticlockwise gives (0, 1).", code="import numpy as np\nt = np.pi / 2\nR = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])\nprint(np.round(R @ np.array([1, 0])).astype(int).tolist())", lang="py"),
        Q("easy", "Homogeneous coordinates let us…", ["write translation as a matrix multiplication by adding an extra 1 to each point", "store colour images", "compress video", "remove noise"], "Rotation, scale and translation then combine into one matrix."),
        Q("medium", "What does this print?", ["[8, 2, 1]", "[3, 4, 1]", "[5, -2, 1]", "[15, -8, 1]"], "The last column adds the shift (5, -2).", code="import numpy as np\nT = np.array([[1, 0, 5], [0, 1, -2], [0, 0, 1]])\nprint((T @ np.array([3, 4, 1])).tolist())", lang="py"),
        Q("easy", "A Sobel kernel is used to find…", ["edges in one direction (horizontal or vertical gradients)", "faces", "text", "the image size"], "Combine x and y results for edge strength."),
        Q("hard", "A pinhole camera has focal length 1000 pixels. A point is 2 m to the right of the optical axis and 10 m away. How far from the image centre does it appear?", ["200 pixels", "20 pixels", "5,000 pixels", "2,000 pixels"], "x = f * X / Z = 1000 * 2 / 10."),
        Q("hard", "High frequencies in an image's Fourier transform correspond to…", ["fine details and sharp edges", "the average brightness", "the image's file name", "the colour of the sky only"], "A low-pass filter removes them and blurs the image."),
    ], ["Write your own 2D convolution in NumPy (no OpenCV), apply a blur and a Sobel kernel to a grayscale photo, and compare with cv2.filter2D.",
        "Rotate and translate a set of points with a 3x3 homogeneous matrix and plot them before and after."]),
    "s3": ("vis-ocv", [
        Q("easy", "HSV is often used for colour detection because…", ["hue separates colour from brightness, so lighting changes matter less", "it uses less memory", "OpenCV can't read RGB", "it is the format of JPEG files"], "Threshold on hue to find a coloured object."),
        Q("medium", "What does this print?", ["[[0, 0, 255]]", "[[0, 255, 255]]", "[[10, 100, 200]]", "[[255, 255, 0]]"], "Only values above 127 become 255.", code="import numpy as np, cv2\nimg = np.array([[10, 100, 200]], dtype=np.uint8)\n_, out = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY)\nprint(out.tolist())", lang="py"),
        Q("easy", "Why blur an image before Canny edge detection?", ["To reduce noise so fewer false edges are found", "To make the image bigger", "To change it to colour", "Canny needs a blurred image to read the file"], "Canny itself also smooths, but extra blur helps on noisy photos."),
        Q("medium", "Canny uses two thresholds. Which is true?", ["Edges above the high threshold are kept; edges between the two are kept only if connected to strong ones", "Only the low threshold matters", "Both thresholds must be equal", "Edges below the low threshold are always kept"], "This is called hysteresis."),
        Q("medium", "What does this print?", ["1", "9", "25", "0"], "A 3x3 erosion shrinks the 3x3 white square to its centre pixel.", code="import numpy as np, cv2\nimg = np.zeros((5, 5), np.uint8)\nimg[1:4, 1:4] = 255\nout = cv2.erode(img, np.ones((3, 3), np.uint8))\nprint(int((out == 255).sum()))", lang="py"),
        Q("easy", "Dilation…", ["grows white regions, filling small holes and gaps", "shrinks white regions", "converts to grayscale", "rotates the image"], "Erosion then dilation (opening) removes small specks."),
        Q("medium", "What does this print?", ["2", "1", "4", "0"], "Two separate filled shapes give two external contours.", code="import numpy as np, cv2\nimg = np.zeros((100, 100), np.uint8)\ncv2.rectangle(img, (10, 10), (30, 30), 255, -1)\ncv2.circle(img, (70, 70), 10, 255, -1)\ncontours, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)\nprint(len(contours))", lang="py"),
        Q("easy", "Otsu's method…", ["picks a threshold automatically from the image histogram", "detects faces", "blurs the image", "reads text"], "It works best when the histogram has two clear peaks."),
        Q("hard", "To turn a tilted photo of a document into a flat top-down view, you use…", ["a homography from at least 4 point pairs (cv2.getPerspectiveTransform and warpPerspective)", "a single rotation", "a Gaussian blur", "histogram equalisation"], "A homography maps one plane to another."),
        Q("hard", "ORB vs SIFT: which is true?", ["ORB is a fast binary-descriptor method; SIFT is usually more robust but slower", "ORB is always more accurate than SIFT", "SIFT works only on colour images", "They do the same thing at the same speed"], "ORB suits real-time use on small devices."),
    ], ["Build a coin or object counter: blur, threshold with Otsu, clean with morphology, find contours and draw the count on the image.",
        "Build a document scanner: find the page's 4 corners, warp it to a top-down view with a homography and apply adaptive thresholding."]),
    "s4": ("vis-cnn", [
        Q("easy", "A 2x2 max pooling layer with stride 2…", ["halves width and height, keeping the strongest value in each 2x2 block", "doubles the image size", "changes colours", "adds new channels"], "Pooling reduces computation and adds some shift tolerance."),
        Q("medium", "How many parameters (with bias) does a 3x3 convolution from 3 input channels to 16 output channels have?", ["448", "432", "144", "160"], "16 x (3 x 3 x 3) weights + 16 biases."),
        Q("medium", "What does this print?", ["[[4, 5], [3, 7]]", "[[3, 2], [1, 7]]", "[[4, 3], [5, 7]]", "[[1, 0], [0, 1]]"], "Each 2x2 block keeps its largest value.", code="import numpy as np\nx = np.array([[1, 3, 2, 0], [4, 2, 1, 5], [0, 1, 7, 2], [3, 2, 1, 1]])\nprint(x.reshape(2, 2, 2, 2).max(axis=(1, 3)).tolist())", lang="py"),
        Q("easy", "You have 800 labelled photos of 5 Indian street foods. The best start is…", ["fine-tune an ImageNet-pretrained model", "train a large CNN from random weights", "use only edge detection", "label 1 million more images first"], "Pretrained features need far less data."),
        Q("easy", "Data augmentation means…", ["random flips, crops and colour changes during training to make the model robust", "adding more layers", "deleting hard images", "changing the test set"], "It creates variety from the same images."),
        Q("medium", "ResNet's skip connections…", ["let gradients flow through very deep networks, making them easier to train", "remove the need for data", "make images bigger", "only work on text"], "The block learns a change added to its input."),
        Q("medium", "Which augmentation is a bad idea for a printed digit classifier?", ["Horizontal flip, because mirrored digits change meaning", "Small rotations", "Slight brightness changes", "Small shifts"], "Augmentations must not change the true label."),
        Q("easy", "Batch normalisation…", ["normalises layer outputs per batch, which makes training faster and more stable", "removes images from a batch", "changes the labels", "is a type of loss"], "It behaves differently in train and eval mode."),
        Q("hard", "Two stacked 3x3 convolution layers with stride 1 have a receptive field of…", ["5x5", "3x3", "6x6", "9x9"], "Each 3x3 layer adds 2 pixels to the field."),
        Q("hard", "A defect classifier scores 98%, but Grad-CAM shows it looks at a label sticker in the corner, not the part. This means…", ["it learned a shortcut from the background; fix the data and re-check", "the model is perfect", "Grad-CAM is broken", "you need a bigger GPU"], "High accuracy can hide shortcut learning."),
    ], ["Fine-tune a pretrained ResNet on a small custom dataset (for example 5 kinds of street food) with augmentation; report accuracy and a confusion matrix.",
        "Run Grad-CAM on 10 right and 10 wrong predictions and write down what the model is looking at."]),
    "s5": ("vis-det", [
        Q("easy", "IoU (intersection over union) is…", ["the overlap area of two boxes divided by the area of their union", "the number of boxes", "the model's speed", "the image size"], "1.0 means the boxes match exactly."),
        Q("medium", "What does this print?", ["0.143", "0.25", "0.5", "0.333"], "Overlap 25, union 100 + 100 - 25 = 175.", code="def iou(a, b):\n    x1, y1 = max(a[0], b[0]), max(a[1], b[1])\n    x2, y2 = min(a[2], b[2]), min(a[3], b[3])\n    inter = max(0, x2 - x1) * max(0, y2 - y1)\n    area = lambda r: (r[2] - r[0]) * (r[3] - r[1])\n    return inter / (area(a) + area(b) - inter)\n\nprint(round(iou((0, 0, 10, 10), (5, 5, 15, 15)), 3))", lang="py"),
        Q("medium", "Non-maximum suppression (NMS)…", ["removes duplicate boxes for the same object, keeping the highest-scoring one", "adds more boxes", "resizes the image", "trains the model"], "Boxes overlapping a better box above an IoU threshold are dropped."),
        Q("easy", "YOLO is…", ["a one-stage detector that predicts boxes and classes in one pass, built for speed", "a labelling tool", "an image format", "a two-stage detector that proposes regions first"], "Faster R-CNN is the classic two-stage design."),
        Q("medium", "mAP@0.5 means…", ["mean average precision, where a detection counts as correct if IoU is at least 0.5", "the model is 50% accurate", "half of the images are used", "the learning rate is 0.5"], "mAP@0.5:0.95 averages over stricter thresholds too."),
        Q("easy", "Semantic vs instance segmentation:", ["semantic labels every pixel by class; instance also separates each object of the same class", "they are the same", "semantic draws boxes only", "instance works only on video"], "Two cars are one 'car' region in semantic, two objects in instance."),
        Q("medium", "In U-Net, the skip connections…", ["pass fine details from the encoder to the decoder for sharp masks", "skip training", "remove the decoder", "only work for boxes"], "That is why U-Net gives precise boundaries."),
        Q("easy", "A YOLO-format label line contains…", ["class, x_center, y_center, width, height, normalised to 0-1", "x_min, y_min, x_max, y_max in pixels with a file name", "only the class name", "an RLE mask"], "One line per object, one .txt file per image."),
        Q("hard", "What does this print? (boxes are x, y, width, height)", ["[0, 2]", "[0, 1, 2]", "[0]", "[1, 2]"], "Box 1 overlaps box 0 with IoU about 0.68 > 0.5, so it is dropped.", code="import cv2\nboxes = [[0, 0, 10, 10], [1, 1, 10, 10], [20, 20, 10, 10]]\nscores = [0.9, 0.8, 0.7]\nkeep = cv2.dnn.NMSBoxes(boxes, scores, 0.5, 0.5)\nprint(sorted(int(i) for i in keep.flatten()))", lang="py"),
        Q("hard", "Segment Anything (SAM)…", ["gives masks from prompts like points or boxes, but does not by itself name the class", "classifies images into 1,000 classes", "only works on medical images", "is an annotation file format"], "Pair it with a detector or text model to get labels."),
    ], ["Label 200 images of one object (for example two-wheeler helmets) and train a small YOLO model; report mAP@0.5 and show 10 failure cases.",
        "Write IoU and NMS from scratch in NumPy and check your results against cv2.dnn.NMSBoxes or torchvision.ops.nms."]),
    "s6": ("vis-video", [
        Q("easy", "Many CCTV and IP cameras stream live video using…", ["RTSP", "SMTP", "FTP only", "Bluetooth"], "cv2.VideoCapture can open an RTSP URL."),
        Q("medium", "Optical flow estimates…", ["how pixels move between two frames", "the colour of each pixel", "the camera's price", "the number of frames"], "Used for motion, stabilisation and tracking."),
        Q("medium", "Tracking-by-detection (like SORT or ByteTrack)…", ["detects objects in each frame and links detections across frames to keep IDs", "detects only in the first frame", "needs no detector", "works only on still images"], "Motion models and IoU matching link boxes."),
        Q("easy", "To count vehicles crossing a line, you need…", ["tracking IDs, so each vehicle is counted once", "only a detector run on one frame", "a bigger image", "OCR"], "Without IDs one vehicle is counted in many frames."),
        Q("medium", "To process a 25 FPS stream in real time, each frame must take at most…", ["40 ms", "25 ms", "4 ms", "250 ms"], "1000 ms / 25 frames = 40 ms per frame."),
        Q("easy", "OCR means…", ["reading text from images, like number plates or printed bills", "object counting", "colour correction", "video compression"], "Tesseract and PaddleOCR are common tools."),
        Q("medium", "Camera calibration finds…", ["the camera's intrinsic parameters (focal length, centre) and lens distortion, often with a chessboard", "the camera's price", "the best resolution", "the frame rate"], "Needed for measurement and 3D work."),
        Q("easy", "Which OpenCV call opens the default webcam?", ["cv2.VideoCapture(0)", "cv2.imread(0)", "cv2.webcam()", "cv2.open_camera('default')"], "Read frames in a loop with .read()."),
        Q("hard", "A stereo camera has focal length 700 pixels and baseline 0.1 m. A point has disparity 35 pixels. How far away is it?", ["2 m", "0.5 m", "20 m", "245 m"], "Depth = focal length x baseline / disparity = 700 x 0.1 / 35."),
        Q("hard", "ID switches in multi-object tracking usually happen when…", ["two objects cross or one is hidden, and the tracker swaps their IDs", "the video is in colour", "the GPU is fast", "objects move slowly in open space"], "Appearance features (re-ID) reduce switches."),
    ], ["Read a traffic video, run a detector and a tracker, and count vehicles crossing a line in each direction.",
        "Calibrate your phone or webcam with a printed chessboard, undistort an image and report the reprojection error."]),
    "s7": ("vis-data", [
        Q("easy", "In COCO format, a bounding box is stored as…", ["[x_min, y_min, width, height] in pixels", "[x_center, y_center, width, height] normalised", "[x_min, y_min, x_max, y_max] normalised", "a single centre point"], "YOLO format uses normalised centres instead."),
        Q("easy", "Labelling guidelines are needed so that…", ["every annotator labels the same way, for example whether to box partly hidden objects", "labelling takes longer", "the model trains faster", "images get smaller"], "Inconsistent labels cap model quality."),
        Q("medium", "What does this print (COCO box to YOLO format)?", ["0.25 0.25 0.25 0.25", "0.125 0.125 0.25 0.25", "200.0 100.0 200 100", "0.5 0.5 0.25 0.25"], "Centre (200, 100) divided by (800, 400); size divided by image size.", code="x, y, w, h = 100, 50, 200, 100\nW, H = 800, 400\nprint((x + w / 2) / W, (y + h / 2) / H, w / W, h / H)", lang="py"),
        Q("medium", "Frames from the same video appear in both train and test sets. The problem is…", ["near-duplicates inflate the test score; split by video or location instead", "nothing, more data is better", "the model will train slower", "the labels will change"], "The test set must look like new, unseen footage."),
        Q("easy", "CVAT and Label Studio are…", ["annotation tools for drawing boxes, polygons and labels", "model servers", "cloud GPUs", "image formats"], "Both can be self-hosted."),
        Q("medium", "Active learning chooses which images to label next by…", ["picking images the model is least sure about", "picking random images only", "picking the smallest files", "picking images already labelled"], "It gets more value from each label."),
        Q("medium", "What does this print?", ["[[2, 0], [1, 2]]", "[[2, 1], [0, 2]]", "[[3, 0], [0, 2]]", "[[1, 1], [1, 2]]"], "Rows are true labels, columns are predictions; one dog was predicted as cat.", code="from sklearn.metrics import confusion_matrix\ny_true = [\"cat\", \"dog\", \"dog\", \"cat\", \"dog\"]\ny_pred = [\"cat\", \"cat\", \"dog\", \"cat\", \"dog\"]\nprint(confusion_matrix(y_true, y_pred, labels=[\"cat\", \"dog\"]).tolist())", lang="py"),
        Q("easy", "Before publishing a dataset of street images from Indian roads, you should…", ["blur faces and number plates", "add your logo", "remove all cars", "convert to grayscale"], "Protect people's privacy."),
        Q("hard", "A model trained only on daytime images fails at night. The best fix is…", ["collect and label night images and test on them; augmentation alone may not cover it", "lower the confidence threshold", "train longer on daytime images", "convert night images to daytime colours by hand"], "Cover the real conditions in training and test data."),
        Q("hard", "How do you check label quality in a large dataset?", ["Review a random sample, measure agreement between annotators and fix the guidelines", "Trust every label", "Check only the first 10 images", "Look only at the model's accuracy"], "Label errors in the test set make metrics misleading."),
    ], ["Write labelling guidelines for one task (what counts, what does not, tricky cases with pictures) and label 100 images in CVAT or Label Studio.",
        "Convert a COCO-format dataset to YOLO format with a script, and check it by drawing the boxes on 10 images."]),
    "s8": ("vis-deploy", [
        Q("easy", "FPS in a vision pipeline means…", ["frames processed per second", "files per second", "filters per sample", "faces per screen"], "Higher FPS means smoother real-time output."),
        Q("medium", "A model takes 25 ms per frame on one stream, with nothing else in the way. What is its maximum FPS?", ["40", "25", "4", "400"], "1000 ms / 25 ms per frame."),
        Q("medium", "INT8 quantisation of a vision model usually needs…", ["a small calibration dataset so accuracy stays close to the original", "a bigger GPU", "new labels", "a colour camera"], "Always compare accuracy before and after."),
        Q("easy", "Exporting a model to ONNX lets you…", ["run it in runtimes like ONNX Runtime, TensorRT or OpenVINO", "label images faster", "train without data", "store videos"], "It decouples training and deployment."),
        Q("medium", "Your edge box has an Intel CPU and no NVIDIA GPU. Which toolkit fits best for fast inference?", ["OpenVINO", "TensorRT", "CUDA", "DeepStream"], "TensorRT and DeepStream need NVIDIA GPUs."),
        Q("easy", "NVIDIA Jetson boards are…", ["small computers with a GPU for running AI at the edge", "cloud storage", "annotation tools", "camera lenses"], "Common in robots, drones and smart cameras."),
        Q("medium", "CLIP…", ["matches images and text in one embedding space, so you can classify with text labels without training", "only compresses images", "is a video codec", "is a labelling format"], "This is called zero-shot classification."),
        Q("easy", "Why run video analytics on an edge device instead of sending all video to the cloud?", ["Lower bandwidth and latency, and footage stays on site for privacy", "Edge devices are always more accurate", "Cloud cannot run models", "It removes the need for a model"], "Send only results or short clips."),
        Q("hard", "Decoding 8 camera streams on the CPU is the bottleneck while the GPU sits at 30%. The best fix is…", ["use hardware video decoding (for example NVDEC with DeepStream) and batch frames across streams", "buy a bigger model", "lower the GPU clock", "add more CPU threads to the model"], "Measure the whole pipeline, not just the model."),
        Q("hard", "A detector was trained with letterbox padding to 640x640, but production code stretches images to 640x640. What happens?", ["Accuracy drops because objects look distorted; preprocess exactly as in training", "Nothing changes", "The model becomes faster and more accurate", "The model crashes every time"], "Train and serve preprocessing must match."),
    ], ["Export your detector to ONNX, run it with ONNX Runtime and compare speed and mAP for FP32 vs FP16 or INT8.",
        "Build a small vision API with FastAPI that takes an image and returns detections as JSON; measure latency over 100 requests."]),
    "s9": ("vis-proj", [
        Q("easy", "What makes a computer vision project convincing?", ["A demo video on real footage plus a GitHub repo with README, metrics and failure cases", "One perfect screenshot", "A list of libraries", "A tutorial notebook with the name changed"], "Showing failures proves you understand the limits."),
        Q("medium", "Which way of describing a vision project is strongest?", ["Trained a YOLO helmet detector on 2,400 labelled images from Indian roads (mAP@0.5 0.87), tracked riders with ByteTrack, and ran at 22 FPS on a Jetson", "Made a YOLO project", "Know OpenCV and PyTorch", "Did a computer vision course"], "Data size, metric, method and speed are all checkable."),
        Q("easy", "You collected images from the internet for a project. Before sharing the dataset you should…", ["check licences and blur faces and number plates", "share everything as it is", "rename the files only", "convert them to PNG"], "Respect licences and privacy."),
        Q("medium", "In an interview, explain your vision project as…", ["problem -> data -> model -> metrics -> speed -> deployment", "only the model name", "how many epochs you trained", "the GPU you used"], "The framework shows end-to-end thinking."),
        Q("hard", "Your model scores 0.9 mAP on your test set but fails on a client's camera. The best answer is…", ["check the domain gap (angle, lighting, resolution), collect and label samples from that camera, and re-evaluate", "say the camera is wrong", "lower the threshold until it works", "train longer on the same data"], "Real sites rarely look like public datasets."),
    ], []),
}


def main():
    topics = sum(len(g["topics"]) for s in S for g in s["groups"])
    ids = [t["id"] for s in S for g in s["groups"] for t in g["topics"]]
    assert len(ids) == len(set(ids)), "duplicate topic ids"
    road = {
        "id": RID, "title": "Computer Vision Engineer",
        "line": f"Teach computers to understand photos and videos: Python, OpenCV, PyTorch, detection, segmentation, tracking, labelling and edge deployment. 10 steps, {topics} topics, practice questions in every step.",
        "motto": "A model that works on your laptop is a start. A model that works on a real camera is the job.",
        "levels": [
            {"id": "fresher", "label": "Fresher", "who": "B.Tech or M.Tech student or graduate who codes in Python", "time": "7-9 months"},
            {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already codes in Python or works in ML", "time": "4-6 months", "quick": ["s1"]},
            {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already builds ML or image processing systems", "time": "2-3 months", "known": ["s1", "s2"]},
        ],
        "freshersTip": "Tip for freshers: also apply for Computer Vision intern, AI/ML intern and Image Processing trainee roles. Startups in retail analytics, agritech, factory inspection and traffic cameras hire for vision skills; a strong demo video on real footage helps a lot.",
        "practice": {"questions": 10, "minutes": 10, "ready": True},
        "finish": ["Process images and video with NumPy and OpenCV", "Train and fine-tune CNNs and vision transformers",
                   "Build object detection and segmentation models", "Track and count objects in video",
                   "Create clean labelled datasets and evaluate models honestly", "Deploy fast models on edge devices and APIs"],
        "steps": S,
    }
    with open(os.path.join(CONTENT, "roadmaps", f"{RID}.json"), "w") as f:
        json.dump(road, f, indent=2, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(CONTENT, "quizzes", f"{RID}.json"), "w") as f:
        json.dump(build_quiz(QUIZ), f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(RID, "topics", topics)


if __name__ == "__main__":
    main()

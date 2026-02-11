const lessons = 'ABCDEFGHIJKLMNÑOPQRSTUVWXYZ'.split('');
const lessonsDiv = document.getElementById('lessons');
const lessonArea = document.getElementById('lesson-area');
const signImage = document.getElementById('sign-image');
const webcam = document.getElementById('webcam');
const feedback = document.getElementById('feedback');
const btnBack = document.getElementById('btn-back');
const btnNext = document.getElementById('btn-next');
let currentLesson = null;
let stream = null;

// Render lessons
lessons.forEach((l, i) => {
  const btn = document.createElement('button');
  btn.textContent = l;
  btn.className = 'bg-blue-500 text-white font-bold py-4 rounded text-2xl hover:bg-blue-700';
  btn.onclick = () => startLesson(i);
  lessonsDiv.appendChild(btn);
});

function startLesson(idx) {
  currentLesson = idx;
  lessonsDiv.classList.add('hidden');
  lessonArea.classList.remove('hidden');
  signImage.src = `signs/${lessons[idx]}.png`;
  feedback.textContent = '';
  btnNext.classList.add('hidden');
  startWebcam();
  captureAndSend();
}

btnBack.onclick = () => {
  stopWebcam();
  lessonArea.classList.add('hidden');
  lessonsDiv.classList.remove('hidden');
};

btnNext.onclick = () => {
  if (currentLesson < lessons.length - 1) {
    startLesson(currentLesson + 1);
  } else {
    alert('¡Felicidades! Completaste todas las lecciones.');
    btnBack.click();
  }
};

function startWebcam() {
  navigator.mediaDevices.getUserMedia({ video: true })
    .then(s => {
      stream = s;
      webcam.srcObject = stream;
    });
}

function stopWebcam() {
  if (stream) {
    stream.getTracks().forEach(track => track.stop());
    stream = null;
  }
  webcam.srcObject = null;
}

function captureAndSend() {
  if (!stream) return;
  const canvas = document.createElement('canvas');
  canvas.width = webcam.videoWidth;
  canvas.height = webcam.videoHeight;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(webcam, 0, 0, canvas.width, canvas.height);
  canvas.toBlob(blob => {
    const formData = new FormData();
    formData.append('image', blob, 'frame.jpg');
    formData.append('target', lessons[currentLesson]);
    fetch('http://localhost:8000/predict', {
      method: 'POST',
      body: formData
    })
      .then(res => res.json())
      .then(data => {
        if (data.result === 'ok') {
          feedback.textContent = '¡Excelente!';
          feedback.className = 'text-green-600 font-bold text-2xl text-center';
          btnNext.classList.remove('hidden');
        } else {
          feedback.textContent = 'Inténtalo de nuevo';
          feedback.className = 'text-red-600 font-bold text-2xl text-center';
          btnNext.classList.add('hidden');
        }
        setTimeout(captureAndSend, 1200);
      })
      .catch(() => {
        feedback.textContent = 'Error de conexión con el servidor';
        feedback.className = 'text-yellow-600 font-bold text-2xl text-center';
        setTimeout(captureAndSend, 2000);
      });
  }, 'image/jpeg');
}

class UIController {
    constructor() {
        this.btnInc = document.getElementById("btn-inc");
        this.btnDec = document.getElementById("btn-dec");
        this.countDisplay = document.getElementById("file-count-display");
        this.presetBtns = document.querySelectorAll(".grid > button");
        this.btnGenerate = document.getElementById("btn-generate");
        this.inputApiKey = document.querySelector('input[type="password"]');
        this.errorMsg = document.getElementById("error-msg");

        this.progressContainer = document.getElementById("progress-container");
        this.progressBar = document.getElementById("progress-bar");
        this.progressText = document.getElementById("progress-text");
        this.statusText = document.getElementById("status-text");
        this.logText = document.getElementById("log-text");
        this.pingIndicator = document.getElementById("ping-indicator");
        this.downloadContainer = document.getElementById("download-link-container");
        this.downloadLink = document.getElementById("download-link");

        this.fileCount = 5;
        this.setupEventListeners();
    }

    setupEventListeners() {
        this.btnInc.onclick = () => this.updateCount(this.fileCount + 1);
        this.btnDec.onclick = () => this.updateCount(this.fileCount - 1);
        this.presetBtns.forEach(
            (btn) => (btn.onclick = () => this.updateCount(parseInt(btn.innerText))),
        );

        const toggleBtn = document.querySelector(".relative.group > button");
        if(toggleBtn) {
            toggleBtn.onclick = (e) => this.toggleApiKeyVisibility(e);
        }
    }

    updateCount(val) {
        this.fileCount = Math.max(1, Math.min(5, val));
        this.countDisplay.innerText = this.fileCount;
        this.presetBtns.forEach((btn) => {
            if (parseInt(btn.innerText) === this.fileCount) {
                btn.className = "h-9 rounded-lg bg-slate-200 text-slate-900 font-semibold text-sm shadow-inner shadow-slate-300 border border-slate-300";
            } else {
                btn.className = "h-9 rounded-lg bg-white border border-slate-200 shadow-sm hover:shadow-md hover:border-slate-300 active:bg-slate-50 text-slate-600 font-medium text-sm transition-all hover:bg-slate-50";
            }
        });
    }

    toggleApiKeyVisibility(e) {
        const type = this.inputApiKey.type === "password" ? "text" : "password";
        this.inputApiKey.type = type;
        e.currentTarget.innerHTML = `<span class="material-symbols-outlined text-[18px]">${type === "password" ? "visibility_off" : "visibility"}</span>`;
    }

    getApiKey() {
        return this.inputApiKey.value.trim();
    }

    showError(msg) {
        let localizedMsg = msg;
        if (msg === "Please enter your Groq API Key") {
            localizedMsg = "Vui lòng nhập Groq API Key hợp lệ";
        }
        this.errorMsg.innerText = localizedMsg;
        this.errorMsg.classList.remove("hidden");
    }

    hideError() {
        this.errorMsg.classList.add("hidden");
    }

    setGeneratingState() {
        this.hideError();
        this.downloadContainer.classList.add("hidden");
        this.btnGenerate.disabled = true;
        this.btnGenerate.classList.add("opacity-50", "cursor-not-allowed");

        this.progressContainer.classList.remove("hidden");
        this.progressBar.style.width = "0%";
        this.progressText.innerText = "0%";
        this.statusText.innerText = "Đang khởi tạo...";
        this.pingIndicator.classList.add("animate-ping");
        this.logText.innerText = "Đang kết nối tới Groq API...";
    }

    updateProgress(percentage, completedFiles, targetFiles, latestMessage) {
        this.progressBar.style.width = `${percentage}%`;
        this.progressText.innerText = `${percentage}%`;
        this.statusText.innerText = `Đang tạo (${completedFiles}/${targetFiles})...`;
        if (latestMessage) {
            this.logText.innerText = latestMessage;
        }
    }

    setCompletedState(data, onResetCallback) {
        this.pingIndicator.classList.remove("animate-ping");
        this.statusText.innerText = "Hoàn tất!";
        this.logText.innerText = `Đã xong. ${data.completed} thành công, ${data.failed} thất bại.`;

        if (data.download_url) {
            this.downloadLink.href = data.download_url;
            this.downloadContainer.classList.remove("hidden");
            fetch("/api/reset", { method: "POST", keepalive: true });
            window.location.assign(data.download_url);
        }
        setTimeout(() => this.resetGenerateButton(), 5000);
    }

    resetGenerateButton() {
        this.btnGenerate.disabled = false;
        this.btnGenerate.classList.remove("opacity-50", "cursor-not-allowed");
    }

    showModal(type) {
        const modal = document.getElementById('legal-modal');
        const content = document.getElementById('legal-modal-content');
        const title = document.getElementById('modal-title');
        const body = document.getElementById('modal-body');
        
        const texts = {
            'terms': {
                title: 'Điều Khoản Sử Dụng (Terms)',
                html: '<p>Tất cả nội dung được ứng dụng tự động tổng hợp bằng AI thông qua Groq.</p><p>Hệ thống chỉ đóng vai trò tự động hóa. <b>Chúng tôi hoàn toàn không chịu trách nhiệm pháp lý</b> về tính chính xác của thông tin, các rủi ro bản quyền hay bất kỳ sai sót thực tế nào có thể xuất hiện trong nội dung văn bản. Việc sử dụng, phát hành hoặc thương mại hóa các tài liệu này là trách nhiệm của người dùng.</p>'
            },
            'privacy': {
                title: 'Chính Sách Bảo Mật (Privacy)',
                html: '<p>Ứng dụng không yêu cầu đăng nhập và không lưu trữ lâu dài tài nguyên hoặc lịch sử tạo PDF.</p><p>Tệp ZIP trên Tmpfiles.org tuân theo chính sách lưu trữ của dịch vụ đó. <b>Groq API Key</b> chỉ được dùng trong bộ nhớ khi xử lý và không được ghi vào log.</p>'
            },
            'support': {
                title: 'Hỗ Trợ (Support)',
                html: '<p>Nếu quá trình tạo bị lỗi hoặc chậm, hãy kiểm tra Groq API Key và hạn mức miễn phí trong Groq Console.</p>'
            },
            'howItWorks': {
                title: 'Hướng dẫn sử dụng (How it works)',
                html: '<ul class="list-disc pl-4 space-y-2 mb-4"><li><b>Bước 1:</b> Groq AI tự chọn các chủ đề có giá trị sử dụng.</li><li><b>Bước 2:</b> AI tạo nội dung tài liệu ở ngôn ngữ phù hợp.</li><li><b>Bước 3:</b> ReportLab chuyển nội dung thành PDF.</li><li><b>Bước 4:</b> Các PDF được nén thành ZIP và tải lên <a href="https://tmpfiles.org/" target="_blank" class="text-blue-500 hover:underline">tmpfiles.org</a>.</li><li><b>Bước 5:</b> Hệ thống trả về đường dẫn tải xuống và giải phóng dữ liệu tạm.</li></ul>'
            }
        };

        title.innerText = texts[type].title;
        body.innerHTML = texts[type].html;

        modal.classList.remove('hidden');
        // Trigger reflow for animation
        void modal.offsetWidth;
        modal.classList.remove('opacity-0');
        content.classList.remove('scale-95');
        content.classList.add('scale-100');
    }

    hideModal() {
        const modal = document.getElementById('legal-modal');
        const content = document.getElementById('legal-modal-content');
        
        modal.classList.add('opacity-0');
        content.classList.remove('scale-100');
        content.classList.add('scale-95');
        
        setTimeout(() => {
            modal.classList.add('hidden');
        }, 300);
    }
}

class AppManager {
    constructor() {
        this.ui = new UIController();
        this.pollInterval = null;
        
        this.ui.btnGenerate.onclick = () => this.startGeneration();
    }

    async startGeneration() {
        const apiKey = this.ui.getApiKey();
        if (!apiKey) {
            this.ui.showError("Vui lòng nhập Groq API Key hợp lệ");
            return;
        }

        this.ui.setGeneratingState();

        try {
            const res = await fetch("/api/start", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    api_key: apiKey,
                    num_files: this.ui.fileCount,
                }),
            });

            const data = await res.json();
            if (data.status === "error") {
                throw new Error(data.message);
            }

            this.pollInterval = setInterval(() => this.checkStatus(), 5000);
        } catch (err) {
            this.ui.showError(err.message);
            this.ui.progressContainer.classList.add("hidden");
            this.ui.resetGenerateButton();
        }
    }

    async checkStatus() {
        try {
            const res = await fetch("/api/status");
            const data = await res.json();

            if (!data.is_running && data.total === 0) return;

            const targetFiles = data.total;
            const completedFiles = data.completed + data.failed;
            const percentage = targetFiles ? Math.round((completedFiles / targetFiles) * 100) : 0;
            const latestMessage = data.messages.length > 0 ? data.messages[data.messages.length - 1] : null;

            this.ui.updateProgress(percentage, completedFiles, targetFiles, latestMessage);

            if (!data.is_running) {
                clearInterval(this.pollInterval);
                if (completedFiles > 0) {
                    this.ui.setCompletedState(data);
                } else {
                    // Fatal error happened before any files could be processed
                    const errorMsg = latestMessage || "Failed to initialize generation.";
                    this.ui.progressContainer.classList.add("hidden");
                    this.ui.showError(errorMsg);
                    this.ui.resetGenerateButton();
                }
            }
        } catch (err) {
            console.error("Polling error:", err);
        }
    }
}

document.addEventListener("DOMContentLoaded", () => {
    window.app = new AppManager();
});

// دالة إرسال الرسالة وتحليل المكونات عبر الباكيند
async function sendChatMessage() {
    const inputElement = document.getElementById("chat-input");
    const resultBox = document.getElementById("chat-box") || document.querySelector(".chat-messages") || document.getElementById("ai-response"); 
    
    const messageText = inputElement.value.trim();
    
    if (!messageText) return;

    // تنظيف الخانة بعد الإرسال
    inputElement.value = "";
    
    if (resultBox) {
        resultBox.innerHTML = "⏳ جاري التحليل الصحي والغذائي عبر المستشار الذكي...";
    }

    try {
        // توجيه الطلب للمسار الجديد والمضمون لتخطي كاش المتصفح
        const response = await fetch('http://127.0.0.1:8000/api/chat', {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message: messageText })
        });

        if (!response.ok) {
            throw new Error(`خطأ من السيرفر: ${response.status}`);
        }

        const data = await response.json();
        
        // عرض الرد العربي المولد من الـ AI وتحويل السطور الجديدة لـ بريك HTML
        if (resultBox) {
            resultBox.innerHTML = data.response.replace(/\n/g, "<br>");
        }

    } catch (error) {
        console.error("Error:", error);
        if (resultBox) {
            resultBox.innerHTML = "❌ خطأ في الاتصال بالمستشار الذكي. تأكد من تشغيل سيرفر البايثون.";
        }
    }
}

// تشغيل الإرسال عند الضغط على زرار Enter في الكيبورد
document.addEventListener("DOMContentLoaded", () => {
    const chatInput = document.getElementById("chat-input");
    if (chatInput) {
        chatInput.addEventListener("keypress", function(event) {
            if (event.key === "Enter") {
                event.preventDefault();
                sendChatMessage();
            }
        });
    }
});
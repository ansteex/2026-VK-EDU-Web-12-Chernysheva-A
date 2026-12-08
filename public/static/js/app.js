function getCookie(name) {
    const cookie = document.cookie
        .split('; ')
        .find((item) => item.startsWith(`${name}=`));
    return cookie ? decodeURIComponent(cookie.split('=').slice(1).join('=')) : '';
}

async function postForm(url, data) {
    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
            'X-CSRFToken': getCookie('csrftoken'),
            'X-Requested-With': 'XMLHttpRequest',
        },
        body: new URLSearchParams(data),
    });
    if (!response.ok) {
        const contentType = response.headers.get('content-type') || '';
        const result = contentType.includes('application/json')
            ? await response.json()
            : null;
        throw new Error(result?.error || `Ошибка запроса (${response.status}).`);
    }
    return response.json();
}

document.addEventListener('click', async (event) => {
    const button = event.target.closest('.vote-button[data-vote-value]');
    if (!button || button.disabled) return;

    const votes = button.closest('[data-vote-url]');
    const buttons = votes.querySelectorAll('.vote-button');
    buttons.forEach((item) => { item.disabled = true; });

    try {
        const result = await postForm(votes.dataset.voteUrl, {
            value: button.dataset.voteValue,
        });
        votes.querySelector('.vote-count').textContent = result.rating;
        buttons.forEach((item) => {
            const active = Number(item.dataset.voteValue) === result.user_vote;
            item.classList.toggle('liked', active && result.user_vote === 1);
            item.classList.toggle('disliked', active && result.user_vote === -1);
        });
    } catch (error) {
        window.alert(error.message);
    } finally {
        buttons.forEach((item) => { item.disabled = false; });
    }
});

document.addEventListener('change', async (event) => {
    const checkbox = event.target.closest('.correct-answer-checkbox');
    if (!checkbox) return;

    const requestedValue = checkbox.checked;
    checkbox.disabled = true;
    try {
        const result = await postForm(checkbox.dataset.correctUrl, {
            is_correct: String(requestedValue),
        });
        checkbox.checked = result.is_correct;
        result.cleared_answer_ids.forEach((answerId) => {
            const other = document.querySelector(
                `#answer-${answerId} .correct-answer-checkbox`,
            );
            if (other) other.checked = false;
        });
    } catch (error) {
        checkbox.checked = !requestedValue;
        window.alert(error.message);
    } finally {
        checkbox.disabled = false;
    }
});

export default defineEventHandler(async (event) => {
    const body = await readBody(event)

    // Опечатка в самом API: эндпоинт называется «/resister», а не «/register».
    // Путь ниже — реальный рабочий путь backend'а, а не наша придумка.
    const registered = await callApi(event, '/api/auth/resister', {
        method: 'POST',
        body: { email: body.email, full_name: body.full_name, password: body.password },
    })
    if (registered.status !== 201) {
        setResponseStatus(event, registered.status)
        return registered.data
    }

    // Пользователь создан — сразу входим под ним в том же запросе BFF, чтобы человеку
    // не вводить пароль второй раз. Если API вдруг перезапустился между двумя вызовами
    // (или упал по другой причине) и вход не удался, аккаунт всё равно создан: отдаём
    // браузеру отдельный статус, чтобы он отправил человека на обычный вход, а не показал
    // ошибку регистрации (пароль и email уже верны, но сессии ещё нет).
    const login = await callApi(event, '/api/auth/login', {
        method: 'POST',
        body: { email: body.email, password: body.password },
    })
    if (login.status !== 201) {
        setResponseStatus(event, 202)
        return { registered: true, loggedIn: false }
    }

    setResponseStatus(event, 201)
    return { registered: true, loggedIn: true, user: login.data }
})

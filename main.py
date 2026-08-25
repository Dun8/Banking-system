from operations import *
import bcrypt

def main2(nickname):
    vibor = input("Что вы хотите сделать?\n1. Перевод\n2. История\n3. Баланс\n4. Выход\nВведите номер выбранной операции: ")
    if vibor == "1":
        spac = information_for_perevodi()
        for i in range(len(spac)):
            print(f'{i+1}. {spac[i][0]}')
        per = int(input('Кому будем переводить?: '))
        skiki = int(input('Сколько будем переводить?: '))
        if not perevod(skiki, spac[per-1][0], nickname):
            print('Недостаточно средств на балансе!')
        else:
            print('Перевод выполнен!')
    elif vibor == "2":
        skikidate, poluch_nick = history(nickname)
        for i in range(len(skikidate)):
            print(f'{i+1}. Отправлена {skikidate[i][0]} для {poluch_nick[i][0]} в {skikidate[i][1].strftime('%Y-%m-%d %H:%M:%S')}')
        main2(nickname)
    elif vibor == "3":
        print(balance(nickname)[0])
        main2(nickname)
    elif vibor == "4":
        main1()
    else:
        main2(nickname)



def main1():
    vhod = input("Что вы хотите сделать?\n1. Вход в аккаунт\n2. Создание аккаунта\n3. Выход\nВведите номер выбранной операции: ")
    if vhod == "1":
        nickname = input('Введите имя пользователя: ')
        password = input('Введите пароль: ')
        if login_account(nickname, password):
            main2(nickname)
    elif vhod == "2":
        #можно условие сделать
        nickname = input('Введите имя пользователя: ')
        email = input('Введите почту: ')
        password = input('Введите пароль: ')
        create_account(nickname, email, bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode())

        main1()
    elif vhod == "3":
        return

if __name__ == "__main__":
    main1()
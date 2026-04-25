import requests
import json

chats_data = {}

URL = "http://pravpaltwix.atwebpages.com/db_bridge.php"
KEY = "YOUR_SECRET_KEY"

def execute(sql):
    if not isinstance(sql, str):
        raise ValueError(f"SQL must be string, got: {type(sql)}")

    response = requests.post(
        URL + "?key=" + KEY,
        data={"sql": sql}
    )
    return response.text

import telebot

def count_new_price(current_price, mod):
    return float(current_price) * (1 + (float(mod) / 4))

TOKEN = "8698447211:AAEBixF9JPWK72ay6QENeG9zzOEMounBD5U"
bot = telebot.TeleBot(TOKEN)

@bot.message_handler(commands=['start'])
def start(message):
    uid = message.from_user.id
    cid = message.chat.id
    if uid not in chats_data:
        chats_data[uid] = {}
        chats_data[uid]['isLogined'] = False
    if chats_data[uid]['isLogined']:
        bot.reply_to(message, "Здраствуйте! Список комманд:\n/market - маркет коинов\n/inv - инвентарь\n/balance - посмотреть текущий баланс")
    else:
        bot.reply_to(message, "Здраствуйте! Для пользования ботом пройдите вход в ваш аккаунт:\n/login [айди] [пароль]")
        
@bot.message_handler(commands=['login'])
def login(message):
    uid = message.from_user.id
    cid = message.chat.id

    if uid not in chats_data:
        chats_data[uid] = {'isLogined': False}

    parts = message.text.split()

    if len(parts) < 3:
        bot.send_message(cid, "Формат: /login id password")
        return

    enteredid = parts[1]
    password = parts[2]

    result = execute(f"""
        SELECT * FROM bank
        WHERE id = '{enteredid}' AND password = '{password}'
    """)

    try:
        data = json.loads(result)
    except:
        bot.send_message(cid, "Ошибка сервера")
        return

    if len(data) > 0:
        chats_data[uid]['isLogined'] = True
        chats_data[uid]['bankid'] = enteredid
        chats_data[uid]['PPTG'] = False
        chats_data[uid]['PTTA'] = False
        chats_data[uid]['LARP'] = False
        bot.send_message(cid, "ЛОГИН УДАЛСЯ ✅")
        start(message)
    else:
        bot.send_message(cid, "НЕВЕРНЫЙ ЛОГИН ❌")


def check_crypto_price(tag):
    result = execute(f"""
        SELECT price FROM crypto
        WHERE tag = '{tag}'
    """)

    try:
        data = json.loads(result)

        # защита
        if not data:
            return "0"

        return data[0]["price"]   # 👈 ВОТ ЭТО ГЛАВНОЕ
    except:
        return "0"

@bot.message_handler(commands=['market'])
def market(message):
    uid = message.from_user.id

    if uid not in chats_data:
        chats_data[uid] = {'isLogined': False}

    if not chats_data[uid]['isLogined']:
        start(message)
        return

    text = f"""
Текущие коины:

<b>ПРАВИТЕЛЬСТВО ПРАВОЙ ПАЛОЧКИ ТВИКС (PPTG)</b>
цена покупки (buy): ${check_crypto_price('PPTG')}
цена продажи (sell): ${count_new_price(check_crypto_price('PPTG'), -1)}
ДЛЯ ПОКУПКИ НАПИШИТЕ /buy PPTG

<b>ПЫТОТЯ (PTTA)</b>
цена покупки (buy): ${check_crypto_price('PTTA')}
цена продажи (sell): ${count_new_price(check_crypto_price('PTTA'), -1)}
ДЛЯ ПОКУПКИ НАПИШИТЕ /buy PTTA

<b>РАЗВЕД-АГЕНСТВО 333 (LARP)</b>
цена покупки (buy): ${check_crypto_price('LARP')}
цена продажи (sell): ${count_new_price(check_crypto_price('LARP'), -1)}
ДЛЯ ПОКУПКИ НАПИШИТЕ /buy LARP
"""

    bot.reply_to(message, text, parse_mode="HTML")
    
def sysbalance(message):
    uid = message.from_user.id
    
    if uid not in chats_data:
        chats_data[uid] = {'isLogined': False}

    if not chats_data[uid]['isLogined']:
        start(message)
        return
    
    result = execute(f"""
        SELECT money FROM bank
        WHERE id = '{chats_data[uid]['bankid']}'
    """)
     
    data = json.loads(result)
    
    return data[0]['money']
@bot.message_handler(commands=['balance'])
def balance(message):
    
    bot.reply_to(message, f'ваш баланс: ${sysbalance(message)}')
    
@bot.message_handler(commands=['buy'])
def buy(message):
    uid = message.from_user.id
    parts = message.text.split()
    
    reqtag = parts[1].upper()
    bal = float(sysbalance(message))
    reqprice = float(check_crypto_price(reqtag))
    if reqprice > bal:
        bot.reply_to(message, f'недостаточно средств! вам нужно еще ${reqprice - bal}')
        return
    elif chats_data[uid][reqtag]:
        bot.reply_to(message, f'у вас уже есть этот коин!')
        return
    else:
        new_price = count_new_price(reqprice, 1)
        execute(f"""
            UPDATE crypto
            SET price = {new_price}
            WHERE tag = '{reqtag}';
        """)
        execute(f"""
            UPDATE bank
            SET money = {bal - reqprice}
            WHERE id = '{chats_data[uid]['bankid']}';
        """)
        bot.reply_to(message, f'УСПЕШНО КУПЛЕНО✅')
        chats_data[uid][reqtag] = True
        balance(message)

@bot.message_handler(commands=['inv'])
def inv(message):
    uid = message.from_user.id
    text = f'''Ваш инвентарь:\n\n'''
    if chats_data[uid]['PPTG']:
        text += f'''<b>ПРАВИТЕЛЬСТВО ПРАВОЙ ПАЛОЧКИ ТВИКС (PPTG)</b>
        цена покупки (buy): ${check_crypto_price('PPTG')}
        цена продажи (sell): ${count_new_price(check_crypto_price('PPTG'), -1)}
        ДЛЯ ПРОДАЖИ НАПИШИТЕ /sell PPTG\n\n
        '''
    if chats_data[uid]['PTTA']:
        text += f'''<b>ПЫТОТЯ (PTTA)</b>
        цена покупки (buy): ${check_crypto_price('PTTA')}
        цена продажи (sell): ${count_new_price(check_crypto_price('PTTA'), -1)}
        ДЛЯ ПРОДАЖИ НАПИШИТЕ /sell PTTA\n\n
        '''
    if chats_data[uid]['LARP']:
        text += f'''<b>РАЗВЕД-АГЕНСТВО 333 (LARP)</b>
        цена покупки (buy): ${check_crypto_price('LARP')}
        цена продажи (sell): ${count_new_price(check_crypto_price('LARP'), -1)}
        ДЛЯ ПРОДАЖИ НАПИШИТЕ /sell LARP\n\n
        '''
    bot.reply_to(message, text, parse_mode="HTML")
    
@bot.message_handler(commands=['sell'])
def sell(message):
    uid = message.from_user.id
    parts = message.text.split()
    
    reqtag = parts[1].upper()
    bal = float(sysbalance(message))
    reqprice = float(check_crypto_price(reqtag))
    price_after_sell = count_new_price(reqprice, -1)
    if price_after_sell <= 0:
        bot.reply_to(message, f'ВЫ НЕ МОЖЕТЕ ПРОДАТЬ ЭТОТ КОИН ТАК КАК ПОСЛЕ ПРОДАЖИ ЕГО СТОИМОСТЬ БУДЕТ МЕНЬШЕ ИЛИ РАВНЯТСЯ 0')
        return
    elif not chats_data[uid][reqtag]:
        bot.reply_to(message, f'у вас нет этого коина!')
        return
    else:
        execute(f"""
            UPDATE crypto
            SET price = {price_after_sell}
            WHERE tag = '{reqtag}';
        """)
        execute(f"""
            UPDATE bank
            SET money = {bal + price_after_sell}
            WHERE id = '{chats_data[uid]['bankid']}';
        """)
        bot.reply_to(message, f'УСПЕШНО ПРОДАНО✅')
        chats_data[uid][reqtag] = False
        balance(message)

bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=20)
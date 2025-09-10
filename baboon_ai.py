from dotenv import load_dotenv
import os
import discord
from openai import OpenAI
from gif import create_gif
import requests
import json


load_dotenv('var.env')
token = os.getenv('token')
apikey = os.getenv('apikey')
valkey=os.getenv('valapi')
header={
    "Authorization" : valkey
}
user_histories = {}

class MyClient(discord.Client):
    async def on_ready(self):
        await self.change_presence(activity=discord.Game(name="Valorant"))
        print(f'Logged on as {self.user}!')


    
            

    async def on_message(self, message):

        if message.author == self.user:
            return

        if message.content.startswith('$help'):
            await message.channel.send("Commands:\n$hi [message] - Chat with the bot.\n$gif - " \
            "Create a GIF from images you upload.\n" \
            "$clear [number] - Clear a number of messages from the chat.\n" \
            "$help - Show this help message.")

        elif message.content.startswith('$hi'):
            print(f'Message from {message.author}: {message.content}')
            user_message = message.content[len('$hi'):].strip()
            user_id = str(message.author.id)


            history = user_histories.get(user_id, [])
            if not history or history[0].get("role") != "system":
                history = [{"role": "system", "content": "Keep your answers short and concise. Remove additional comments like 'Here you are:' or 'Let me know if you want anything else'. Give human like responses. If asked to introduce yourself, refer to yourself as OliGamerBoi, a twitch streamer. If anyone ask any questions about Ben, refuse it and say you dont talk bad about your owner. "}] + history

            history.append({"role": "user", "content": user_message})

            history = history[-10:]

            try:
                client = OpenAI(
                    base_url="https://openrouter.ai/api/v1",
                    api_key=apikey,
                )

                completion = client.chat.completions.create(
                    extra_headers={},
                    extra_body={},
                    model="deepseek/deepseek-chat-v3.1:free",
                    messages=history
                )
                bot_reply = completion.choices[0].message.content

                max_length = 2000
                reply_chunks = [bot_reply[i:i+max_length] for i in range(0, len(bot_reply), max_length)]


                history.append({"role": "assistant", "content": reply_chunks[0]})
                history = history[-10:]
                user_histories[user_id] = history


                for chunk in reply_chunks:
                    await message.channel.send(chunk)
            except Exception as e:
                await message.channel.send(f"An error occurred: {e}")
                

        elif message.content.startswith('$gif'):
            print('hello')
            filenames = []
            if not os.path.exists('images'):
                os.makedirs('images')
            try:
                await message.channel.send("I will help you create a GIF! Send your images below and i'll convert it into a GIF! Say 'done' when you are finished. Make sure all images are the same size!")
                while True:
                    msg = await self.wait_for('message', check=lambda m: m.author == message.author and m.channel == message.channel)
                    if msg.content.lower() == 'done':

                        break
                    elif msg.attachments:
                        for attachment in msg.attachments:
                            if attachment.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                                await attachment.save(f"images/{attachment.filename}")
                                filenames.append(f"images/{attachment.filename}")
                                await message.channel.send(f"Saved {attachment.filename}")
                            else:
                                await message.channel.send("Please upload an image file (png, jpg, jpeg).")
                    else:
                        await message.channel.send("Please upload an image or type 'done' to finish.")

                create_gif(filenames)
                await message.channel.send("Here is your GIF!", file=discord.File("team.gif"))
                os.remove("team.gif")
                for file in filenames:
                    os.remove(file)
            except Exception as e:
                await message.channel.send(f"An error occurred: {e}")


        elif message.content.startswith('$clear'):
            print('clear')
            amt = message.content[len('$clear'):].strip()
            if amt.isdigit():
                await message.channel.purge(limit=int(amt) + 1)
                await message.channel.send(f"Deleted {amt} messages.", delete_after=10)
            else:
                await message.channel.send("Please provide a valid number of messages to clear.")


        elif message.content.startswith('$valinfo'):
            
            print('valinfo')
            try:
                user = message.content[len('$valinfo'):].strip().replace(" ","")
                name=user.split('#')
                url=f"https://api.henrikdev.xyz/valorant/v3/mmr/ap/pc/{name[0]}/{name[1]}"
                response=requests.get(url,headers=header)
                data=response.json()
                if data['status']==404:
                    await message.channel.send("Account not found. Please check the username and tag.")
                else:
                    if data['data']['current']['tier']['name']=='Unrated':
                        output = (
                        "```yaml\n"
                        f"Account: {data['data']['account']['name']}#{data['data']['account']['tag']}\n\n"
                        f"Current MMR: {data['data']['current']['tier']['name']} | Games needed to get a rank: {data['data']['current']['games_needed_for_rating']}\n\n"
                        f"Highest Rank: {data['data']['peak']['tier']['name']} | Season: {data['data']['peak']['season']['short']}\n"
                        "```")

                    else:
                        winrate=(data['data']['seasonal'][-1]['wins']/data['data']['seasonal'][-1]['games'])*100
                        losses=data['data']['seasonal'][-1]['games']-data['data']['seasonal'][-1]['wins']
                        output = (
                            "```yaml\n"
                            f"Account: {data['data']['account']['name']}#{data['data']['account']['tag']}\n\n"
                            f"Current MMR: {data['data']['current']['tier']['name']} | {data['data']['current']['rr']} RR\n\n"
                            f"Highest Rank: {data['data']['peak']['tier']['name']} | Season: {data['data']['peak']['season']['short']}\n\n"
                            f"Leaderboard Placement: {data['data']['current']['leaderboard_placement']['rank']}\n\n"
                            f"Win rate for this season: {round(winrate,1)}% | Played {data['data']['seasonal'][-1]['games']} games with {data['data']['seasonal'][-1]['wins']} wins and {losses} losses"
                            "```"
                        )
                        print(data['data']['seasonal'][-1])
                        print(data['data']['seasonal'][-1]['games'])
                        print(data['data']['seasonal'][-1]['wins'])

                    await message.channel.send(output)
                    if data['data']['current']['tier']['id']<data['data']['peak']['tier']['id']:
                        await message.channel.send("WASHED ALERT")
            except Exception as e:
                print(e)
                await message.channel.send(f"An Error Occured! Please enter a valid input!")

            



    

intents = discord.Intents.default()
intents.message_content = True
intents.presences = True

client = MyClient(intents=intents)
client.run(token)




from dotenv import load_dotenv
import os
import discord
from discord import app_commands
from discord.ext import commands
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

class MyBot(commands.Bot):

    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.presences = True
        super().__init__(command_prefix='/',intents=intents)

    async def on_ready(self):
        await self.change_presence(activity=discord.Game(name="Valorant"))
        print(f'Logged on as {self.user}!')
        try:
            synced = await self.tree.sync()
            print('synced')
        except Exception as e:
            print(e)



    
            

    async def on_message(self, message):

        if message.author == self.user:
            return

        if message.content.startswith('$help'):
            await message.channel.send("Commands:\n$hi [message] - Chat with the bot.\n$gif - " \
            "Create a GIF from images you upload.\n" \
            "$clear [number] - Clear a number of messages from the chat.\n" \
            "$valinfo [user] - Gets statistics of the user's Valorant account.\n"\
            "$help - Show this help message.")

        elif message.content.startswith('$hi'):
            print(f'Message from {message.author}: {message.content}')
            user_message = message.content[len('$hi'):].strip()
            user_id = str(message.author.id)


            history = user_histories.get(user_id, [])
            if not history or history[0].get("role") != "system":
                history = [{"role": "system", "content": "Keep your answers short and concise. Remove additional comments like 'Here you are:' or 'Let me know if you want anything else'. Give human like responses. If asked to introduce yourself, refer to yourself as OliGamerBoi, a twitch streamer. Have a playful tone, like youre friends with everyone."}] + history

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


        # elif message.content.startswith('$valinfo'):
            
        #     print('valinfo')
        #     try:
        #         user = message.content[len('$valinfo'):].strip().replace(" ","")
        #         name=user.split('#')
        #         url=f"https://api.henrikdev.xyz/valorant/v3/mmr/ap/pc/{name[0]}/{name[1]}"
        #         response=requests.get(url,headers=header)
        #         data=response.json()
        #         if data['status']==404:
        #             await message.channel.send("Account not found. Please check the username and tag.")
        #         else:
        #             if data['data']['current']['tier']['name']=='Unrated':
        #                 output = (
        #                 "```yaml\n"
        #                 f"Account: {data['data']['account']['name']}#{data['data']['account']['tag']}\n\n"
        #                 f"Current MMR: {data['data']['current']['tier']['name']} | Games needed to get a rank: {data['data']['current']['games_needed_for_rating']}\n\n"
        #                 f"Highest Rank: {data['data']['peak']['tier']['name']} | Season: {data['data']['peak']['season']['short']}\n"
        #                 "```")

        #             elif data['data']['current']['leaderboard_placement'] != None:
        #                 winrate=(data['data']['seasonal'][-1]['wins']/data['data']['seasonal'][-1]['games'])*100
        #                 losses=data['data']['seasonal'][-1]['games']-data['data']['seasonal'][-1]['wins']
        #                 output = (
        #                     "```yaml\n"
        #                     f"Account: {data['data']['account']['name']}#{data['data']['account']['tag']}\n\n"
        #                     f"Current MMR: {data['data']['current']['tier']['name']} | {data['data']['current']['rr']} RR\n\n"
        #                     f"Highest Rank: {data['data']['peak']['tier']['name']} | Season: {data['data']['peak']['season']['short']}\n\n"
        #                     f"Leaderboard Placement: {data['data']['current']['leaderboard_placement']['rank']}\n\n"
        #                     f"Win rate for this season: {round(winrate,1)}% | Played {data['data']['seasonal'][-1]['games']} games with {data['data']['seasonal'][-1]['wins']} wins and {losses} losses"
        #                     "```"
        #                 )
        #             else:
        #                 winrate=(data['data']['seasonal'][-1]['wins']/data['data']['seasonal'][-1]['games'])*100
        #                 losses=data['data']['seasonal'][-1]['games']-data['data']['seasonal'][-1]['wins']
        #                 output = (
        #                     "```yaml\n"
        #                     f"Account: {data['data']['account']['name']}#{data['data']['account']['tag']}\n\n"
        #                     f"Current MMR: {data['data']['current']['tier']['name']} | {data['data']['current']['rr']} RR\n\n"
        #                     f"Highest Rank: {data['data']['peak']['tier']['name']} | Season: {data['data']['peak']['season']['short']}\n\n"
        #                     f"Win rate for this season: {round(winrate,1)}% | Played {data['data']['seasonal'][-1]['games']} games with {data['data']['seasonal'][-1]['wins']} wins and {losses} losses"
        #                     "```"
        #                 )

        #             await message.channel.send(output)
        #             if data['data']['current']['tier']['id']<data['data']['peak']['tier']['id']:
        #                 await message.channel.send("WASHED ALERT")
        #     except Exception as e:
        #         print(e)
        #         await message.channel.send(f"An Error Occured! Please enter a valid input!")

        # elif message.content.startswith("$recentmatch"):
            

            

bot = MyBot()

@bot.tree.command(name='valinfo',description='Get stats for a Valorant account.')
async def valinfo_slash(interaction:discord.Interaction,player:str):
    print('valinfo')
    await interaction.response.defer()
    try:
        name=player.split('#')
        url=f"https://api.henrikdev.xyz/valorant/v3/mmr/ap/pc/{name[0]}/{name[1]}"
        response=requests.get(url,headers=header)
        data=response.json()
        if data['status']==404:
            await interaction.followup.send("Account not found. Please check the username and tag.")
        else:
            if data['data']['current']['tier']['name']=='Unrated':
                output = (
                "```yaml\n"
                f"Account: {data['data']['account']['name']}#{data['data']['account']['tag']}\n\n"
                f"Current MMR: {data['data']['current']['tier']['name']} | Games needed to get a rank: {data['data']['current']['games_needed_for_rating']}\n\n"
                f"Highest Rank: {data['data']['peak']['tier']['name']} | Season: {data['data']['peak']['season']['short']}\n"
                "```")

            elif data['data']['current']['leaderboard_placement'] != None:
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
            else:
                winrate=(data['data']['seasonal'][-1]['wins']/data['data']['seasonal'][-1]['games'])*100
                losses=data['data']['seasonal'][-1]['games']-data['data']['seasonal'][-1]['wins']
                output = (
                    "```yaml\n"
                    f"Account: {data['data']['account']['name']}#{data['data']['account']['tag']}\n\n"
                    f"Current MMR: {data['data']['current']['tier']['name']} | {data['data']['current']['rr']} RR\n\n"
                    f"Highest Rank: {data['data']['peak']['tier']['name']} | Season: {data['data']['peak']['season']['short']}\n\n"
                    f"Win rate for this season: {round(winrate,1)}% | Played {data['data']['seasonal'][-1]['games']} games with {data['data']['seasonal'][-1]['wins']} wins and {losses} losses"
                    "```"
                )

            await interaction.followup.send(output)

    except Exception as e:
        print(e)
        await interaction.followup.send(f"An Error Occured! Please enter a valid input!")

@bot.tree.command(name='recentmatch' , description='View statistics of your recent match')
async def recentmatch_slash(interaction:discord.Interaction, player:str):
    print('recentmatch')
    await interaction.response.defer()
    try:
        name=player.split('#')
        url=f"https://api.henrikdev.xyz/valorant/v2/mmr-history/ap/pc/{name[0]}/{name[1]}"
        mmrresponse=requests.get(url,headers=header)
        mmrdata=mmrresponse.json()
        if mmrdata['status']==404:
            await interaction.followup.send("Account not found. Please check the username and tag.")
        else:
            url=f"https://api.henrikdev.xyz/valorant/v4/match/ap/{mmrdata['data']['history'][0]['match_id']}"
            matchresponse=requests.get(url,headers=header)
            matchdata=matchresponse.json()

            

            print(matchdata)
            output=(f"Your most recent match statistics\n"
            f"Map: {matchdata['data']['metadata']['map']['name']}\n"
            f"Rank: {mmrdata['data']['history'][0]['tier']['name']} | RR gained: {mmrdata['data']['history'][0]['last_change']}\n"
            f"K/DA: {matchdata['data']['metadata']['map']['name']}"
            )
            print(output)
            await interaction.followup.send(output)

    except Exception as e:
        print('ERROR',e)
        await interaction.followup.send('An error occurred! Please enter a valid input')


bot.run(token)




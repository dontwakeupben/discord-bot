from dotenv import load_dotenv
import os

import discord
from discord import app_commands
from discord.ext import commands
from discord.ui import Button,View

from openai import OpenAI

from gif import create_gif

import requests
import json
import asyncio

from datetime import datetime, timedelta


load_dotenv('var.env')
token = os.getenv('token')
apikey = os.getenv('apikey')
valkey=os.getenv('valapi')
header={
    "Authorization" : valkey
}
user_histories = {}
ai_lock=asyncio.Lock()



teams={'Red':0,
       'Blue':1}

def get_player_card_url(card_id):
    return f"https://media.valorant-api.com/playercards/{card_id}/displayicon.png"

def get_map_image_url_by_id(map_id):
    return f"https://media.valorant-api.com/maps/{map_id}/splash.png"

# class DetailedMatch(View):
#     def __init__(self, matchdata, name, mmrdata, *, timeout=180):
#         super().__init__(timeout=timeout)
#         self.matchdata = matchdata
#         self.name = name
#         self.mmrdata = mmrdata
    
#     @discord.ui.button(label='Detailed Stats', style=discord.ButtonStyle.secondary)
#     async def detailed_match_stats(self, interaction: discord.Interaction, button: Button):
#         await interaction.response.defer()
        
#         # Create a new, more detailed embed using the data already passed to the view
#         detailedEmbed = discord.Embed(title="Detailed Match Statistics", color=discord.Color.blue())
        
#         # Add all players from both teams
#         red_team = []
#         blue_team = []
        
#         for player in self.matchdata['data']['players']:
#             if player['team_id'] == 'Red':
#                 red_team.append(player)
#             else:
#                 blue_team.append(player)
        
#         # Add team statistics
#         detailedEmbed.add_field(
#             name="🔴 Red Team", 
#             value="\n".join([f"{p['name']}: {p['stats']['kills']}/{p['stats']['deaths']}/{p['stats']['assists']}" for p in red_team]),
#             inline=True
#         )
        
#         detailedEmbed.add_field(
#             name="🔵 Blue Team", 
#             value="\n".join([f"{p['name']}: {p['stats']['kills']}/{p['stats']['deaths']}/{p['stats']['assists']}" for p in blue_team]),
#             inline=True
#         )
        
#         await interaction.edit_original_response(embed=detailedEmbed)
        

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
            "/valinfo [user] - Gets statistics of the user's Valorant account.\n"\
            "/recentmatch [user] - Gets statistics of the user's recent Valorant match.\n"\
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
            async with ai_lock:
                try:
                    client = OpenAI(
                        base_url="https://openrouter.ai/api/v1",
                        api_key=apikey,
                    )

                    completion = client.chat.completions.create(
                        extra_headers={},
                        extra_body={},
                        model="openrouter/sonoma-dusk-alpha",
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
        #         await message.channel.send(f"An error occurred: {e}")
        #        

        # elif message.content.startswith("$recentmatch"):
            

            

bot = MyBot()

@bot.tree.command(name='valinfo', description='Get stats for a Valorant account')
async def valinfo_slash(interaction:discord.Interaction, player:str):
    print('valinfo')
    await interaction.response.defer()
    try:
        name=player.split('#')

        url=f"https://api.henrikdev.xyz/valorant/v3/mmr/ap/pc/{name[0]}/{name[1]}"
        response=requests.get(url,headers=header)
        data=response.json()

        url=f"https://api.henrikdev.xyz/valorant/v2/account/{name[0]}/{name[1]}"
        response=requests.get(url,headers=header)
        accdata=response.json()



        if response.status_code==404 or 'data' not in data:
            await interaction.followup.send("Account not found. Please check the username and tag.")
        else:
            # Calculate win rate and losses
            games = data['data']['seasonal'][-1]['games']
            wins = data['data']['seasonal'][-1]['wins']
            losses = games - wins
            winrate = (wins/games)*100 if games > 0 else 0

            #Account details
            accdata2=accdata['data']
            level=accdata2['account_level']
            region=accdata2['region']
            card=get_player_card_url(accdata2['card'])



            # Create embed
            outputEmbed = discord.Embed(
                title=f"{data['data']['account']['name']}#{data['data']['account']['tag']}",
                description=f"Valorant Account Statistics",
                color=discord.Color.pink()  # Valorant red color
            )
            
            # # Set player card if available
            # outputEmbed.set_thumbnail(url=get_player_card_url(data['data']['account']))
            outputEmbed.set_thumbnail(url=card)



            # Current rank info
            outputEmbed.add_field(
                name="Current Rank", 
                value=f"{data['data']['current']['tier']['name']} ({data['data']['current']['rr']} RR)", 
                inline=True
            )
            
            # Peak rank info
            outputEmbed.add_field(
                name="Peak Rank", 
                value=f"{data['data']['peak']['tier']['name']} ({data['data']['peak']['season']['short']})", 
                inline=True
            )
            
            # Add empty field to force new line
            outputEmbed.add_field(name="\u200b", value="\u200b", inline=True)
            
            # Season stats
            outputEmbed.add_field(name="Games", value=games, inline=True)
            outputEmbed.add_field(name="Wins", value=wins, inline=True)
            outputEmbed.add_field(name="Losses", value=losses, inline=True)
            
            # Win rate
            outputEmbed.add_field(
                name="Win Rate", 
                value=f"{round(winrate, 1)}%", 
                inline=False
            )
            
            # # Add leaderboard position if available
            # if 'leaderboard_placement' in data['data']['current']:
            #     outputEmbed.add_field(
            #         name="Leaderboard Position", 
            #         value=f"#{data['data']['current']['leaderboard_placement']['rank']}", 
            #         inline=False
            #     )
            
            
            await interaction.followup.send(embed=outputEmbed)
            
            # Check if washed (peak rank is higher than current)
            if data['data']['current']['tier']['id'] < data['data']['peak']['tier']['id']:
                await interaction.channel.send("🚿 **WASHED ALERT** 🚿")
                
    except Exception as e:
        print(e)
        await interaction.followup.send(f"An Error Occurred! Please enter a valid input!")

@bot.tree.command(name='recentmatch' , description='View statistics of your recent match')
async def recentmatch_slash(interaction:discord.Interaction, player:str):
    print('recentmatch')
    await interaction.response.defer()
    try:
        name=player.split('#')
        url=f"https://api.henrikdev.xyz/valorant/v2/mmr-history/ap/pc/{name[0]}/{name[1]}"
        mmrresponse=requests.get(url,headers=header)
        mmrdata=mmrresponse.json()
        if mmrresponse.status_code==404:
            await interaction.followup.send("Account not found. Please check the username and tag.")
        else:
            url=f"https://api.henrikdev.xyz/valorant/v4/match/ap/{mmrdata['data']['history'][0]['match_id']}"
            matchresponse=requests.get(url,headers=header)
            matchdata=matchresponse.json()
            



            # print(matchdata['data']['players'])


            for player in matchdata['data']['players']:
                # avg=matchdata['data']['players']["tier"]
                if player['name'] == name[0] and player['tag']==name[1]:
                    kills=player['stats']['kills']
                    deaths=player['stats']['deaths']
                    headshot=(player['stats']['headshots']/(player['stats']['headshots']+player['stats']['bodyshots']+player['stats']['legshots']))*100
                    team=player['team_id']
                    cardID=player['customization']['card']
                    agent=player['agent']['name']
            

            playerteam=matchdata['data']['teams'][teams[team]]
            won=playerteam['rounds']['won']
            lost=playerteam['rounds']['lost']
            outcome=playerteam['won']


            matchstats=matchdata['data']['metadata']
            mode=matchstats['queue']['name']
            server=matchstats['cluster']

            gamedate=matchstats['started_at']
            gamedateform=datetime.fromisoformat(gamedate.replace('Z','+00:00'))
            gamedateform=gamedateform+timedelta(hours=8)
            formatted_time = gamedateform.strftime("%b %d, %Y at %I:%M %p")

            gamelen=matchstats["game_length_in_ms"]
            minutes=int(gamelen/60000)
            seconds=int(gamelen%60000)/1000
            gamelenFormatted = f"{minutes}m {round(seconds)}s"



            



            print(gamedate)
            if deaths==0:
                kda=float(kills)
            else:
                kda=round(kills/deaths,2)

            cardurl=get_player_card_url(cardID)
            mapurl=get_map_image_url_by_id(matchdata['data']['metadata']['map']['id'])

            


            # print(matchdata['data']['teams'])

            if outcome:
                outputEmbed=discord.Embed(color=discord.Color.green())
            else:
                outputEmbed=discord.Embed(color=discord.Color.red())



            outputEmbed.set_author(name=f"{name[0]}#{name[1]}'s recent match statistics\n\n")
            outputEmbed.title=f"Match {'WON' if outcome else 'LOST'} ({mode})"
            # outputEmbed.description=gamelenFormatted
            outputEmbed.set_footer(text=f"{formatted_time} | Game Length: {gamelenFormatted}\n{server}")

            outputEmbed.add_field(name="", value=f"Map: **{matchdata['data']['metadata']['map']['name']}**\nScore: **{won}-{lost}**\nAgent: **{agent}**",inline=False)
            # outputEmbed.add_field(name="Score", value=f"{won}-{lost}",inline=True)
            # outputEmbed.add_field(name='Agent', value=agent, inline=True)


            outputEmbed.set_thumbnail(url=cardurl)
            outputEmbed.set_image(url=mapurl)

        

            outputEmbed.add_field(name='Rank',value=mmrdata['data']['history'][0]['tier']['name'],inline=True)
            outputEmbed.add_field(name=f"RR {'Gained' if outcome else 'Lost'}",value=mmrdata['data']['history'][0]['last_change'],inline=True)
            outputEmbed.add_field(name='\u200b', value='\u200b', inline=True)
           

            outputEmbed.add_field(name='K/DA',value=kda,inline=True)
            outputEmbed.add_field(name='Kills',value=kills,inline=True)
            outputEmbed.add_field(name='Deaths',value=deaths,inline=True)
            
            # outputEmbed.add_field(name='Extra Stats',value=f"{round(headshot)} HS%  ", inline=False)





            # view = DetailedMatch(matchdata, name, mmrdata)
            await interaction.followup.send(embed=outputEmbed)
            


            ## OLD CODE
            # output=("```yaml\n"
            # f"{name[0]}#{name[1]}'s recent match statistics\n\n"
            # f"Map: {matchdata['data']['metadata']['map']['name']} | Match {'won' if mmrdata['data']['history'][0]['last_change']>0 else 'lost'}\n\n"
            # f"Rank: {mmrdata['data']['history'][0]['tier']['name']} | RR gained: {mmrdata['data']['history'][0]['last_change']}\n\n"
            # f"K/DA: {round(kills/deaths,2)} | Kills: {kills} | Deaths: {deaths}\n\n"
            # f"Extra Stats: {round(headshot,2)} HS%"
            # "```")
            # print(output)
            # await interaction.followup.send(output)

    except Exception as e:
        print('ERROR',e)
        await interaction.followup.send('An error occurred! Please enter a valid input')


bot.run(token)




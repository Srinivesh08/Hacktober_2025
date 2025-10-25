import streamlit as st
import requests
import json
from datetime import datetime
import pandas as pd

# Initialize session state
if 'claims' not in st.session_state:
    st.session_state.claims = []
if 'discussions' not in st.session_state:
    st.session_state.discussions = {}

def check_claim_with_api(claim_text):
    """Check claim using NewsAPI for related articles"""
    try:
        api_key = st.secrets.get("newsapi_key", "demo_key")
        url = f"https://newsapi.org/v2/everything?q={claim_text}&sortBy=relevancy&apiKey={api_key}"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            return data.get('articles', [])[:3]
    except:
        pass
    return []

def get_sentiment_score(text):
    """Simple sentiment analysis (mock implementation)"""
    positive_words = ['true', 'verified', 'confirmed', 'accurate', 'reliable']
    negative_words = ['false', 'fake', 'misleading', 'incorrect', 'unverified']
    
    text_lower = text.lower()
    pos_count = sum(1 for word in positive_words if word in text_lower)
    neg_count = sum(1 for word in negative_words if word in text_lower)
    
    if pos_count > neg_count:
        return "Positive"
    elif neg_count > pos_count:
        return "Negative"
    return "Neutral"

st.set_page_config(page_title="Fact-Check Platform", page_icon="🔍", layout="wide")

st.title("🔍 Crowd-Powered Fact-Checking Platform")
st.markdown("*Verify claims through community collaboration and evidence*")

# Sidebar
st.sidebar.header("Navigation")
page = st.sidebar.selectbox("Choose a page", ["Submit Claim", "Browse Claims", "Discussions"])

if page == "Submit Claim":
    st.header("Submit a New Claim")
    
    with st.form("claim_form"):
        claim_text = st.text_area("Enter the claim to fact-check:", height=100)
        evidence = st.text_area("Provide supporting evidence (URLs, sources):", height=80)
        category = st.selectbox("Category", ["Politics", "Health", "Technology", "Science", "Other"])
        
        submitted = st.form_submit_button("Submit Claim")
        
        if submitted and claim_text:
            # Check with external API
            related_articles = check_claim_with_api(claim_text)
            
            new_claim = {
                'id': len(st.session_state.claims) + 1,
                'text': claim_text,
                'evidence': evidence,
                'category': category,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M"),
                'upvotes': 0,
                'downvotes': 0,
                'status': 'Under Review',
                'related_articles': related_articles
            }
            
            st.session_state.claims.append(new_claim)
            st.session_state.discussions[new_claim['id']] = []
            
            st.success("Claim submitted successfully!")
            
            if related_articles:
                st.subheader("Related News Articles Found:")
                for article in related_articles:
                    with st.expander(f"📰 {article.get('title', 'No title')[:100]}..."):
                        st.write(f"**Source:** {article.get('source', {}).get('name', 'Unknown')}")
                        st.write(f"**Description:** {article.get('description', 'No description')}")
                        if article.get('url'):
                            st.write(f"**Link:** {article['url']}")

elif page == "Browse Claims":
    st.header("Browse and Vote on Claims")
    
    if not st.session_state.claims:
        st.info("No claims submitted yet. Be the first to submit one!")
    else:
        # Filter options
        col1, col2 = st.columns(2)
        with col1:
            category_filter = st.selectbox("Filter by category", ["All"] + ["Politics", "Health", "Technology", "Science", "Other"])
        with col2:
            sort_by = st.selectbox("Sort by", ["Newest", "Most Upvoted", "Most Controversial"])
        
        # Filter and sort claims
        filtered_claims = st.session_state.claims
        if category_filter != "All":
            filtered_claims = [c for c in filtered_claims if c['category'] == category_filter]
        
        if sort_by == "Most Upvoted":
            filtered_claims = sorted(filtered_claims, key=lambda x: x['upvotes'], reverse=True)
        elif sort_by == "Most Controversial":
            filtered_claims = sorted(filtered_claims, key=lambda x: abs(x['upvotes'] - x['downvotes']), reverse=True)
        else:  # Newest
            filtered_claims = sorted(filtered_claims, key=lambda x: x['timestamp'], reverse=True)
        
        # Display claims
        for claim in filtered_claims:
            with st.container():
                st.markdown("---")
                
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    st.subheader(f"Claim #{claim['id']}")
                    st.write(claim['text'])
                    st.caption(f"Category: {claim['category']} | Submitted: {claim['timestamp']}")
                    
                    if claim['evidence']:
                        with st.expander("View Evidence"):
                            st.write(claim['evidence'])
                
                with col2:
                    if st.button(f"👍 {claim['upvotes']}", key=f"up_{claim['id']}"):
                        claim['upvotes'] += 1
                        st.rerun()
                    
                    if st.button(f"👎 {claim['downvotes']}", key=f"down_{claim['id']}"):
                        claim['downvotes'] += 1
                        st.rerun()
                
                with col3:
                    credibility_score = claim['upvotes'] - claim['downvotes']
                    if credibility_score > 5:
                        st.success("✅ Likely True")
                    elif credibility_score < -5:
                        st.error("❌ Likely False")
                    else:
                        st.warning("⚠️ Under Review")
                    
                    st.metric("Credibility", credibility_score)

elif page == "Discussions":
    st.header("Community Discussions")
    
    if not st.session_state.claims:
        st.info("No claims to discuss yet.")
    else:
        claim_options = {f"Claim #{c['id']}: {c['text'][:50]}...": c['id'] for c in st.session_state.claims}
        selected_claim_text = st.selectbox("Select a claim to discuss:", list(claim_options.keys()))
        selected_claim_id = claim_options[selected_claim_text]
        
        selected_claim = next(c for c in st.session_state.claims if c['id'] == selected_claim_id)
        
        st.subheader(f"Discussion for Claim #{selected_claim_id}")
        st.write(f"**Claim:** {selected_claim['text']}")
        
        # Display existing discussions
        discussions = st.session_state.discussions.get(selected_claim_id, [])
        
        if discussions:
            st.subheader("Comments:")
            for i, comment in enumerate(discussions):
                with st.container():
                    st.markdown(f"**Comment #{i+1}** - {comment['timestamp']}")
                    st.write(comment['text'])
                    sentiment = get_sentiment_score(comment['text'])
                    if sentiment == "Positive":
                        st.success(f"Sentiment: {sentiment}")
                    elif sentiment == "Negative":
                        st.error(f"Sentiment: {sentiment}")
                    else:
                        st.info(f"Sentiment: {sentiment}")
                    st.markdown("---")
        
        # Add new comment
        st.subheader("Add Your Comment:")
        with st.form(f"comment_form_{selected_claim_id}"):
            comment_text = st.text_area("Your analysis or additional evidence:", height=100)
            submit_comment = st.form_submit_button("Post Comment")
            
            if submit_comment and comment_text:
                new_comment = {
                    'text': comment_text,
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M"),
                    'sentiment': get_sentiment_score(comment_text)
                }
                
                if selected_claim_id not in st.session_state.discussions:
                    st.session_state.discussions[selected_claim_id] = []
                
                st.session_state.discussions[selected_claim_id].append(new_comment)
                st.success("Comment added!")
                st.rerun()

# Footer
st.markdown("---")
st.markdown("*Built with Streamlit | Powered by community collaboration*")